from fastapi import APIRouter

from app.Customer_support_assistant.main.agents.workflow import run_support_workflow
from app.schema.assistant import AssistantChatRequest, AssistantChatResponse

router = APIRouter(prefix="/assistant", tags=["Assistant"])


@router.post(
    "/chat",
    response_model=AssistantChatResponse,
    summary="Chat with AI Customer Support Assistant",
    description=(
        "Run NeMo Guardrails and the Google ADK multi-agent support workflow "
        "(Order, Policy, Refund HITL, Answer) with LangSmith tracing."
    ),
)
async def chat_with_assistant(body: AssistantChatRequest) -> AssistantChatResponse:
    result = await run_support_workflow(
        user_message=body.message,
        customer_id=body.customer_id,
        thread_id=body.thread_id,
    )
    return AssistantChatResponse(**result)
