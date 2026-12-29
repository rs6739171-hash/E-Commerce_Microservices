from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from functools import lru_cache
import logging
import os
from typing import Any, Literal
from uuid import UUID, uuid4

from google.adk.agents import LlmAgent
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.adk.tools import ToolContext
from google.genai import types
from pydantic import BaseModel, Field
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlmodel import col, select

from app.Customer_support_assistant.main.config import settings
from app.Customer_support_assistant.main.services.guardrails import check_guardrails
from app.Customer_support_assistant.main.services.memory import (
    create_thread_id,
    search_memories,
    search_policies,
)
from app.Customer_support_assistant.main.services.tracing import (
    configure_langsmith,
    traceable,
)
from app.core.ws import ws_manager
from app.database.models import (
    Customer,
    KnowledgeDocument,
    Order,
    RefundRequest,
    SupportEvent,
    SupportMessage,
)
from app.database.session import async_session, engine
from app.services.notification import NotificationService

logger = logging.getLogger(__name__)
APP_NAME = "shoply_customer_support"
ESTIMATED_WAIT_TIME = "15–30 minutes (up to 24 hours for orders over $200)"
RETURN_WINDOW_DAYS = 30


class SupportWorkflowState(BaseModel):
    """Shared workflow state passed across Supervisor and specialist ADK agents."""

    thread_id: str = Field(default_factory=lambda: str(create_thread_id()))
    customer_id: str = "anonymous"
    actor_role: str = "customer"
    actor_email: str = ""
    question: str = ""
    order_id: str | None = None
    order_data: dict[str, Any] | None = None
    policies: list[str] = Field(default_factory=list)
    refund_request_id: str | None = None
    refund_status: Literal[
        "none", "eligible", "pending_approval", "approved", "rejected", "ineligible"
    ] = "none"
    waiting_message: str | None = None
    final_answer: str = ""


def _parse_uuid_or_none(value: str | None) -> UUID | None:
    if not value:
        return None
    try:
        return UUID(str(value))
    except ValueError:
        return None


def _is_order_authorized(
    order: Order,
    actor_id: str,
    actor_role: str,
    actor_email: str,
) -> bool:
    """Enforce RBAC and ownership checks deterministically in code."""
    if actor_role == "admin":
        return True
    if actor_role != "customer":
        return False
    actor_uuid = _parse_uuid_or_none(actor_id)
    if actor_uuid is not None and order.customer_id == actor_uuid:
        return True
    if (
        actor_email
        and order.customer
        and order.customer.strip().lower() == actor_email.strip().lower()
    ):
        return True
    return False


def _is_within_return_window(order: Order) -> bool:
    created_at = getattr(order, "created_at", None)
    if created_at is None:
        return True
    if created_at.tzinfo is None:
        created_at = created_at.replace(tzinfo=timezone.utc)
    return (datetime.now(timezone.utc) - created_at).days <= RETURN_WINDOW_DAYS


# --- 2. Order Agent Tool (PostgreSQL) ---


@traceable(name="order_agent.get_order_from_db", run_type="tool")
async def get_order_from_db(
    order_id: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Retrieve order details from PostgreSQL by order ID (e.g. ORD-1001)."""
    normalized_id = order_id.strip().upper()
    actor_id = str(tool_context.state.get("customer_id") or "")
    actor_role = str(tool_context.state.get("actor_role") or "customer")
    actor_email = str(tool_context.state.get("actor_email") or "")

    async with async_session() as session:
        order = await session.get(Order, normalized_id)
        if order is None:
            tool_context.state["order_id"] = normalized_id
            tool_context.state["order_data"] = None
            return {"found": False, "order_id": normalized_id}

        if not _is_order_authorized(order, actor_id, actor_role, actor_email):
            tool_context.state["order_id"] = normalized_id
            tool_context.state["order_data"] = None
            return {
                "found": False,
                "order_id": normalized_id,
                "error": (
                    "Access denied. Customers can only inspect their own orders, "
                    "and sellers/delivery partners cannot look up customer orders via support chat."
                ),
            }

        payload = {
            "found": True,
            "id": order.id,
            "customer": order.customer,
            "status": order.status,
            "amount": float(order.amount) if order.amount is not None else 0.0,
            "delivered": order.delivered,
            "refunded": order.refunded,
            "quantity": order.quantity,
            "product_id": str(order.product_id) if order.product_id else None,
        }
        tool_context.state["order_id"] = order.id
        tool_context.state["order_data"] = payload
        return payload


# --- 3. Policy Agent Tool (Pinecone RAG + PostgreSQL fallback) ---


_POLICY_CACHE: dict[str, list[str]] = {}


@traceable(name="policy_agent.retrieve_company_policies", run_type="retriever")
async def retrieve_company_policies(
    query: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Retrieve relevant company policies from cache, Pinecone, or PostgreSQL fallback."""
    cache_key = query.strip().lower()
    if cache_key in _POLICY_CACHE:
        policies = _POLICY_CACHE[cache_key]
        tool_context.state["policies"] = policies
        return {"policies": policies, "count": len(policies), "cached": True}

    policies: list[str] = []
    try:
        policies = search_policies(query, top_k=4)
    except Exception:
        policies = []

    if not policies:
        async with async_session() as session:
            rows = (await session.execute(select(KnowledgeDocument))).scalars().all()
            policies = [f"{doc.title or doc.id}: {doc.body or ''}" for doc in rows[:4]]

    if policies:
        _POLICY_CACHE[cache_key] = policies
    tool_context.state["policies"] = policies
    return {"policies": policies, "count": len(policies), "cached": False}


# --- 4. Refund Agent & HITL Tools ---


@traceable(name="refund_agent.check_refund_eligibility", run_type="tool")
async def check_refund_eligibility(
    order_id: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Check deterministically whether an order is eligible for store-manager refund review."""
    normalized_id = order_id.strip().upper()
    actor_id = str(tool_context.state.get("customer_id") or "")
    actor_role = str(tool_context.state.get("actor_role") or "customer")
    actor_email = str(tool_context.state.get("actor_email") or "")

    if actor_role not in {"customer", "admin"}:
        tool_context.state["refund_status"] = "ineligible"
        return {
            "eligible": False,
            "reason": (
                f"Accounts with role '{actor_role}' cannot request refunds. "
                "Only the customer who placed the order may request a refund. "
                "Delivery partners should use the Report Issue action in the Partner Portal."
            ),
        }

    async with async_session() as session:
        order = await session.get(Order, normalized_id)
        if order is None:
            tool_context.state["refund_status"] = "ineligible"
            return {"eligible": False, "reason": f"Order {normalized_id} not found."}

        if not _is_order_authorized(order, actor_id, actor_role, actor_email):
            tool_context.state["refund_status"] = "ineligible"
            return {
                "eligible": False,
                "reason": "Access denied: you can only request refunds for your own orders.",
            }

        if order.refunded:
            tool_context.state["refund_status"] = "ineligible"
            return {
                "eligible": False,
                "reason": f"Order {order.id} has already been refunded and cannot be refunded again.",
            }

        if not _is_within_return_window(order):
            tool_context.state["refund_status"] = "ineligible"
            return {
                "eligible": False,
                "reason": f"Order {order.id} is outside the {RETURN_WINDOW_DAYS}-day return window.",
            }

        existing_pending = await session.scalar(
            select(RefundRequest).where(
                col(RefundRequest.order_id) == order.id,
                col(RefundRequest.decision) == "pending",
            )
        )
        if existing_pending is not None:
            tool_context.state["refund_status"] = "pending_approval"
            tool_context.state["refund_request_id"] = str(existing_pending.id)
            return {
                "eligible": True,
                "already_pending": True,
                "refund_request_id": str(existing_pending.id),
                "order_id": order.id,
                "reason": f"A refund request ({existing_pending.id}) for order {order.id} is already pending Store Manager approval.",
            }

        status_low = (order.status or "").lower()
        eligible_statuses = {"delayed", "lost in transit", "cancelled", "delivered"}
        if status_low not in eligible_statuses and not order.delivered:
            tool_context.state["refund_status"] = "ineligible"
            return {
                "eligible": False,
                "reason": f"Order {order.id} is currently '{order.status}'. Orders in transit or processing require cancellation or delivery review first.",
            }

        tool_context.state["refund_status"] = "eligible"
        return {
            "eligible": True,
            "order_id": order.id,
            "amount": float(order.amount) if order.amount is not None else 0.0,
            "status": order.status,
            "requires_human_approval": True,
        }


@traceable(name="refund_agent.request_manager_approval", run_type="tool")
async def request_manager_approval(
    order_id: str,
    reason: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Pause the refund workflow for Store Manager HITL approval with RBAC & idempotency."""
    normalized_id = order_id.strip().upper()
    thread_id = str(tool_context.state.get("thread_id") or create_thread_id())
    actor_id = str(tool_context.state.get("customer_id") or "")
    actor_role = str(tool_context.state.get("actor_role") or "customer")
    actor_email = str(tool_context.state.get("actor_email") or "")

    if actor_role not in {"customer", "admin"}:
        tool_context.state["refund_status"] = "ineligible"
        return {
            "submitted": False,
            "reason": (
                f"Accounts with role '{actor_role}' cannot submit refund requests. "
                "Delivery partners should use the Report Issue action in the Partner Portal."
            ),
        }

    created_new = False
    async with async_session() as session:
        order = await session.get(Order, normalized_id)
        if order is None:
            return {"submitted": False, "reason": f"Order {normalized_id} not found."}
        if not _is_order_authorized(order, actor_id, actor_role, actor_email):
            tool_context.state["refund_status"] = "ineligible"
            return {
                "submitted": False,
                "reason": "Access denied: you can only submit refund requests for your own orders.",
            }
        if order.refunded:
            tool_context.state["refund_status"] = "ineligible"
            return {
                "submitted": False,
                "reason": f"Order {order.id} is already refunded.",
            }
        if not _is_within_return_window(order):
            tool_context.state["refund_status"] = "ineligible"
            return {
                "submitted": False,
                "reason": f"Order {order.id} is outside the {RETURN_WINDOW_DAYS}-day return window.",
            }
        status_low = (order.status or "").lower()
        eligible_statuses = {"delayed", "lost in transit", "cancelled", "delivered"}
        if status_low not in eligible_statuses and not order.delivered:
            tool_context.state["refund_status"] = "ineligible"
            return {
                "submitted": False,
                "reason": f"Order {order.id} is currently '{order.status}' and is not yet eligible for refund review.",
            }

        existing = await session.scalar(
            select(RefundRequest).where(
                col(RefundRequest.order_id) == order.id,
                col(RefundRequest.decision) == "pending",
            )
        )
        if existing is None:
            req = RefundRequest(
                id=uuid4(),
                thread_id=thread_id,
                order_id=order.id,
                requested_by_customer_id=(
                    _parse_uuid_or_none(actor_id) if actor_role == "customer" else None
                ),
                decision="pending",
                reason=reason[:500] if reason else None,
                amount=order.amount if order.amount is not None else Decimal("0.00"),
            )
            session.add(req)
            session.add(
                SupportEvent(
                    id=uuid4(),
                    thread_id=thread_id,
                    kind="hitl_refund_requested",
                    detail={
                        "refund_request_id": str(req.id),
                        "order_id": order.id,
                        "reason": reason,
                        "actor_role": actor_role,
                        "estimated_wait_time": ESTIMATED_WAIT_TIME,
                    },
                )
            )
            try:
                await session.commit()
                await session.refresh(req)
                created_new = True
            except IntegrityError:
                await session.rollback()
                req = await session.scalar(
                    select(RefundRequest).where(
                        col(RefundRequest.order_id) == order.id,
                        col(RefundRequest.decision) == "pending",
                    )
                )
                if req is None:
                    raise
        else:
            req = existing

    if created_new:
        await ws_manager.broadcast(
            "admin",
            {
                "type": "refund_requested",
                "refund_request_id": str(req.id),
                "order_id": order.id,
                "amount": float(req.amount),
            },
        )

    waiting_msg = (
        f"Your refund request ({req.id}) for order {order.id} is pending Store Manager approval. "
        f"Estimated waiting time: {ESTIMATED_WAIT_TIME}."
    )
    tool_context.state["refund_request_id"] = str(req.id)
    tool_context.state["refund_status"] = "pending_approval"
    tool_context.state["waiting_message"] = waiting_msg

    # Trigger ADK HITL confirmation pause when supported by the runtime
    if hasattr(tool_context, "request_confirmation"):
        tool_context.request_confirmation(
            hint=f"Store Manager approval required for refund {req.id} on order {order.id}",
            payload={
                "refund_request_id": str(req.id),
                "order_id": order.id,
                "amount": float(req.amount),
                "reason": reason,
            },
        )

    return {
        "submitted": True,
        "idempotent_duplicate": not created_new,
        "status": "pending_approval",
        "refund_request_id": str(req.id),
        "estimated_wait_time": ESTIMATED_WAIT_TIME,
        "waiting_message": waiting_msg,
    }


@traceable(name="hitl.resolve_manager_decision", run_type="tool")
async def resolve_manager_decision(
    refund_request_id: str | UUID,
    approved: bool,
    manager_note: str = "",
) -> dict[str, Any]:
    """Complete the HITL step, append decision to chat thread, broadcast WS, and notify customer by email."""
    req_uuid = (
        refund_request_id
        if isinstance(refund_request_id, UUID)
        else UUID(str(refund_request_id))
    )
    recipient_email: str | None = None
    amount_str = "0.00"
    thread_id = ""
    order_id = ""
    decision = "approved" if approved else "rejected"
    decided_at: datetime | None = None

    async with async_session() as session:
        req = await session.get(RefundRequest, req_uuid)
        if req is None:
            return {"found": False, "detail": "Refund request not found"}

        req.decision = decision
        req.manager_note = manager_note.strip() or None
        req.decided_at = datetime.now(timezone.utc)
        session.add(req)

        order = await session.get(Order, req.order_id)
        if order is not None:
            if approved:
                order.refunded = True
                order.status = "Refunded"
                session.add(order)
            if order.customer and "@" in order.customer:
                recipient_email = order.customer.strip()

        if recipient_email is None and req.requested_by_customer_id is not None:
            cust = await session.get(Customer, req.requested_by_customer_id)
            if cust is not None:
                recipient_email = cust.email

        note_suffix = f" Manager note: {req.manager_note}" if req.manager_note else ""
        decision_msg = (
            f"Store Manager update: your refund request ({req.id}) for order {req.order_id} "
            f"(${req.amount:.2f}) has been {req.decision.upper()}.{note_suffix}"
        )
        msg_row = SupportMessage(
            id=uuid4(),
            thread_id=req.thread_id,
            role="assistant",
            content=decision_msg,
        )
        session.add(msg_row)
        session.add(
            SupportEvent(
                id=uuid4(),
                thread_id=req.thread_id,
                kind="hitl_manager_decision",
                detail={
                    "refund_request_id": str(req.id),
                    "order_id": req.order_id,
                    "decision": req.decision,
                    "manager_note": req.manager_note or "",
                },
            )
        )
        await session.commit()

        amount_str = f"{req.amount:.2f}"
        thread_id = req.thread_id
        order_id = req.order_id
        decided_at = req.decided_at
        msg_payload = {
            "id": str(msg_row.id),
            "thread_id": req.thread_id,
            "role": "assistant",
            "content": decision_msg,
            "created_at": msg_row.created_at.isoformat(),
        }

    ws_payload = {
        "type": "refund_decision",
        "refund_request_id": str(req_uuid),
        "order_id": order_id,
        "decision": decision,
        "manager_note": manager_note.strip(),
        "decided_at": decided_at.isoformat() if decided_at else None,
        "message": msg_payload,
    }
    await ws_manager.broadcast(f"support:{thread_id}", ws_payload)
    await ws_manager.broadcast("admin", ws_payload)

    if recipient_email:
        try:
            await NotificationService().send_refund_decision_email(
                recipient_email=recipient_email,
                order_id=order_id,
                refund_request_id=str(req_uuid),
                amount=amount_str,
                decision=decision,
                manager_note=manager_note.strip(),
            )
        except Exception as exc:
            logger.warning("Refund decision email failed (%s)", exc)

    return {
        "found": True,
        "refund_request_id": str(req_uuid),
        "order_id": order_id,
        "decision": decision,
        "manager_note": manager_note.strip(),
        "decided_at": decided_at.isoformat() if decided_at else None,
    }


# --- Google ADK Agents ---

order_agent = LlmAgent(
    name="order_agent",
    model=settings.MODEL_NAME,
    description="Retrieves order information from PostgreSQL using order IDs.",
    instruction=(
        "You are the Order Agent. Use get_order_from_db to look up order details "
        "from PostgreSQL whenever an order ID is mentioned."
    ),
    tools=[get_order_from_db],
)

policy_agent = LlmAgent(
    name="policy_agent",
    model=settings.MODEL_NAME,
    description="Retrieves Shoply company policies from Pinecone.",
    instruction=(
        "You are the Policy Agent. Use retrieve_company_policies to fetch relevant "
        "store policies (refunds, returns, cancellations, shipping, privacy)."
    ),
    tools=[retrieve_company_policies],
)

refund_agent = LlmAgent(
    name="refund_agent",
    model=settings.MODEL_NAME,
    description="Checks refund eligibility and pauses for Store Manager HITL approval.",
    instruction=(
        "You are the Refund & HITL Agent. First call check_refund_eligibility. "
        "If eligible, ALWAYS call request_manager_approval to pause for Store Manager "
        "approval and clearly communicate the estimated waiting time to the customer. "
        "Never approve or execute an automatic refund."
    ),
    tools=[check_refund_eligibility, request_manager_approval],
)

answer_agent = LlmAgent(
    name="answer_agent",
    model=settings.MODEL_NAME,
    description="Generates the final polite, policy-grounded customer response.",
    instruction=(
        "You are the Answer Agent. Synthesize the order data, retrieved policies, and "
        "refund HITL status from shared state into a clear, helpful customer response. "
        "If refund_status is pending_approval, explicitly state the waiting time."
    ),
)

supervisor_agent = LlmAgent(
    name="supervisor_agent",
    model=settings.MODEL_NAME,
    description="Single-hop Shoply Customer Support Agent with Order, Policy, and Refund HITL tools.",
    instruction=(
        "You are Shoply's Customer Support Assistant. Answer concisely and follow store policies:\n"
        "1. Use get_order_from_db whenever an order ID (e.g., ORD-1001) is mentioned.\n"
        "2. Use retrieve_company_policies for store policy questions (returns, refunds, cancellations, shipping).\n"
        "3. For refund requests, first call check_refund_eligibility; if eligible, ALWAYS call request_manager_approval "
        "to pause for Store Manager HITL approval and clearly state the estimated waiting time.\n"
        "Never approve automatic refunds or disclose secrets."
    ),
    tools=[
        get_order_from_db,
        retrieve_company_policies,
        check_refund_eligibility,
        request_manager_approval,
    ],
)

_adk_schema_ready = False


@lru_cache(maxsize=1)
def get_session_service() -> DatabaseSessionService:
    """Return a PostgreSQL-backed ADK session service in the dedicated 'adk' schema."""
    return DatabaseSessionService(
        db_url=settings.POSTGRES_URL,
        connect_args={"server_settings": {"search_path": "adk"}},
    )


async def _ensure_adk_schema() -> None:
    global _adk_schema_ready
    if _adk_schema_ready:
        return
    async with engine.begin() as conn:
        await conn.execute(text("CREATE SCHEMA IF NOT EXISTS adk"))
    _adk_schema_ready = True


@traceable(name="shoply.run_support_workflow", run_type="chain")
async def run_support_workflow(
    user_message: str,
    customer_id: str = "anonymous",
    thread_id: str | None = None,
    actor_role: str = "customer",
    actor_email: str = "",
) -> dict[str, Any]:
    """Run the Google ADK multi-agent support & HITL refund workflow."""
    configure_langsmith()
    resolved_thread = thread_id or str(create_thread_id())
    os.environ["GOOGLE_API_KEY"] = (
        settings.GEMINI_API_KEY or settings.GEMINI_API_KEY_2
    )

    guard, memories = await asyncio.gather(
        check_guardrails(user_message),
        search_memories(
            thread_id=resolved_thread,
            question=user_message,
            customer_id=customer_id,
        ),
    )
    guard_raw = guard.get("raw")
    if isinstance(guard_raw, dict) and guard_raw.get("blocked"):
        answer_text = str(guard["content"])
        async with async_session() as db:
            db.add(
                SupportMessage(
                    id=uuid4(), thread_id=resolved_thread, role="user", content=user_message
                )
            )
            db.add(
                SupportMessage(
                    id=uuid4(), thread_id=resolved_thread, role="assistant", content=answer_text
                )
            )
            await db.commit()
        return {
            "thread_id": resolved_thread,
            "answer": answer_text,
            "refund_status": "none",
            "refund_request_id": None,
            "waiting_message": None,
        }
    initial_state = SupportWorkflowState(
        thread_id=resolved_thread,
        customer_id=customer_id,
        actor_role=actor_role,
        actor_email=actor_email,
        question=user_message,
    ).model_dump()
    initial_state["customer_memories"] = memories

    await _ensure_adk_schema()
    session_service = get_session_service()
    session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=customer_id,
        session_id=resolved_thread,
    )
    if session is None:
        await session_service.create_session(
            app_name=APP_NAME,
            user_id=customer_id,
            session_id=resolved_thread,
            state=initial_state,
        )
        async with async_session() as db:
            db.add(
                SupportEvent(
                    id=uuid4(),
                    thread_id=resolved_thread,
                    kind="thread_owner",
                    detail={"actor_id": customer_id, "actor_role": actor_role},
                )
            )
            await db.commit()
    else:
        session.state["customer_id"] = customer_id
        session.state["actor_role"] = actor_role
        session.state["actor_email"] = actor_email
        session.state["thread_id"] = resolved_thread

    runner = Runner(
        agent=supervisor_agent,
        app_name=APP_NAME,
        session_service=session_service,
    )
    content = types.Content(
        role="user",
        parts=[types.Part.from_text(text=user_message)],
    )

    final_answer = ""
    async for event in runner.run_async(
        user_id=customer_id,
        session_id=resolved_thread,
        new_message=content,
    ):
        if event.is_final_response() and event.content and event.content.parts:
            final_answer = "".join(
                part.text or "" for part in event.content.parts
            ).strip()

    updated_session = await session_service.get_session(
        app_name=APP_NAME,
        user_id=customer_id,
        session_id=resolved_thread,
    )
    state = updated_session.state if updated_session else {}
    resolved_answer = final_answer or str(state.get("waiting_message") or "")

    async with async_session() as db:
        db.add(
            SupportMessage(
                id=uuid4(), thread_id=resolved_thread, role="user", content=user_message
            )
        )
        db.add(
            SupportMessage(
                id=uuid4(),
                thread_id=resolved_thread,
                role="assistant",
                content=resolved_answer,
            )
        )
        await db.commit()

    return {
        "thread_id": resolved_thread,
        "answer": resolved_answer,
        "refund_status": state.get("refund_status", "none"),
        "refund_request_id": state.get("refund_request_id"),
        "waiting_message": state.get("waiting_message"),
    }
