from fastapi import APIRouter
from sqlmodel import col, select

from app.Customer_support_assistant.main.agents.workflow import run_support_workflow
from app.api.dependencies import ActorDep, SessionDep
from app.core.exceptions import ClientNotAuthorized
from app.database.models import SupportEvent, SupportMessage
from app.schema.assistant import (
    AssistantChatRequest,
    AssistantChatResponse,
    SupportMessageRead,
)

router = APIRouter(prefix="/assistant", tags=["Assistant"])


@router.post(
    "/chat",
    response_model=AssistantChatResponse,
    summary="Chat with AI Customer Support Assistant",
    description=(
        "Authenticated endpoint running NeMo Guardrails and the Google ADK multi-agent "
        "support workflow (Order, Policy, Refund HITL) with server-side RBAC and LangSmith tracing."
    ),
    responses={401: {"description": "Authentication required"}},
)
async def chat_with_assistant(
    body: AssistantChatRequest,
    actor: ActorDep,
) -> AssistantChatResponse:
    # Always derive identity & role from JWT; never trust body.customer_id
    result = await run_support_workflow(
        user_message=body.message,
        customer_id=actor.id,
        thread_id=body.thread_id,
        actor_role=actor.role,
        actor_email=actor.email,
    )
    return AssistantChatResponse(**result)


@router.get(
    "/threads/{thread_id}/messages",
    response_model=list[SupportMessageRead],
    summary="Get support thread messages",
    description="Return persisted messages for a support chat thread owned by the authenticated actor (or any thread for admin).",
    responses={
        401: {"description": "Authentication required"},
        403: {"description": "Not authorized to read this thread"},
    },
)
async def get_thread_messages(
    thread_id: str,
    actor: ActorDep,
    session: SessionDep,
) -> list[SupportMessage]:
    if actor.role != "admin":
        owner_event = await session.scalar(
            select(SupportEvent).where(
                col(SupportEvent.thread_id) == thread_id,
                col(SupportEvent.kind) == "thread_owner",
            )
        )
        if owner_event is not None and isinstance(owner_event.detail, dict):
            if owner_event.detail.get("actor_id") != actor.id:
                raise ClientNotAuthorized("You are not authorized to view this support thread")

    result = await session.execute(
        select(SupportMessage)
        .where(col(SupportMessage.thread_id) == thread_id)
        .order_by(col(SupportMessage.created_at).asc())
    )
    return list(result.scalars().all())
