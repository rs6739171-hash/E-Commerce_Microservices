from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from decimal import Decimal
from functools import lru_cache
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
from app.database.models import KnowledgeDocument, Order, RefundRequest, SupportEvent
from app.database.session import async_session, engine

APP_NAME = "shoply_customer_support"
ESTIMATED_WAIT_TIME = "15–30 minutes (up to 24 hours for orders over $200)"


class SupportWorkflowState(BaseModel):
    """Shared workflow state passed across Supervisor and specialist ADK agents."""

    thread_id: str = Field(default_factory=lambda: str(create_thread_id()))
    customer_id: str = "anonymous"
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


# --- 2. Order Agent Tool (PostgreSQL) ---


@traceable(name="order_agent.get_order_from_db", run_type="tool")
async def get_order_from_db(
    order_id: str,
    tool_context: ToolContext,
) -> dict[str, Any]:
    """Retrieve order details from PostgreSQL by order ID (e.g. ORD-1001)."""
    normalized_id = order_id.strip().upper()
    async with async_session() as session:
        order = await session.get(Order, normalized_id)
        if order is None:
            tool_context.state["order_id"] = normalized_id
            tool_context.state["order_data"] = None
            return {"found": False, "order_id": normalized_id}

        payload = {
            "found": True,
            "id": order.id,
            "customer": order.customer,
            "status": order.status,
            "amount": float(order.amount) if order.amount is not None else 0.0,
            "delivered": order.delivered,
            "refunded": order.refunded,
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
    """Check whether an order is eligible for a store-manager refund review."""
    normalized_id = order_id.strip().upper()
    async with async_session() as session:
        order = await session.get(Order, normalized_id)
        if order is None:
            tool_context.state["refund_status"] = "ineligible"
            return {"eligible": False, "reason": f"Order {normalized_id} not found."}

        if order.refunded:
            tool_context.state["refund_status"] = "ineligible"
            return {
                "eligible": False,
                "reason": f"Order {order.id} has already been refunded and cannot be refunded again.",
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
    """Pause the refund workflow for Store Manager HITL approval and return waiting time."""
    normalized_id = order_id.strip().upper()
    thread_id = str(tool_context.state.get("thread_id") or create_thread_id())

    async with async_session() as session:
        order = await session.get(Order, normalized_id)
        if order is None:
            return {"submitted": False, "reason": f"Order {normalized_id} not found."}
        if order.refunded:
            tool_context.state["refund_status"] = "ineligible"
            return {
                "submitted": False,
                "reason": f"Order {order.id} is already refunded.",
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
                decision="pending",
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
                        "estimated_wait_time": ESTIMATED_WAIT_TIME,
                    },
                )
            )
            await session.commit()
            await session.refresh(req)
        else:
            req = existing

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
    """Complete the HITL step when the Store Manager approves or rejects a refund."""
    req_uuid = (
        refund_request_id
        if isinstance(refund_request_id, UUID)
        else UUID(str(refund_request_id))
    )
    async with async_session() as session:
        req = await session.get(RefundRequest, req_uuid)
        if req is None:
            return {"found": False, "detail": "Refund request not found"}

        req.decision = "approved" if approved else "rejected"
        req.decided_at = datetime.now(timezone.utc)
        session.add(req)

        if approved:
            order = await session.get(Order, req.order_id)
            if order is not None:
                order.refunded = True
                session.add(order)

        session.add(
            SupportEvent(
                id=uuid4(),
                thread_id=req.thread_id,
                kind="hitl_manager_decision",
                detail={
                    "refund_request_id": str(req.id),
                    "order_id": req.order_id,
                    "decision": req.decision,
                    "manager_note": manager_note,
                },
            )
        )
        await session.commit()
        return {
            "found": True,
            "refund_request_id": str(req.id),
            "order_id": req.order_id,
            "decision": req.decision,
            "decided_at": req.decided_at.isoformat() if req.decided_at else None,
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
        return {
            "thread_id": resolved_thread,
            "answer": guard["content"],
            "refund_status": "none",
            "refund_request_id": None,
            "waiting_message": None,
        }
    initial_state = SupportWorkflowState(
        thread_id=resolved_thread,
        customer_id=customer_id,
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

    return {
        "thread_id": resolved_thread,
        "answer": final_answer or str(state.get("waiting_message") or ""),
        "refund_status": state.get("refund_status", "none"),
        "refund_request_id": state.get("refund_request_id"),
        "waiting_message": state.get("waiting_message"),
    }
