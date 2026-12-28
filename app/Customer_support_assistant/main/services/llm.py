from functools import lru_cache
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import Runnable
from langchain_google_genai import ChatGoogleGenerativeAI

from app.Customer_support_assistant.main.config import settings
from app.Customer_support_assistant.main.services.tracing import (
    configure_langsmith,
    traceable,
)


@lru_cache(maxsize=1)
def chatmodels() -> ChatGoogleGenerativeAI:
    return ChatGoogleGenerativeAI(
        model=settings.MODEL_NAME,
        google_api_key=settings.GEMINI_API_KEY,
    )


@lru_cache(maxsize=1)
def fallback_chatmodels() -> ChatGoogleGenerativeAI:
    api_key = settings.GEMINI_API_KEY_2.strip() or settings.GEMINI_API_KEY
    return ChatGoogleGenerativeAI(
        model=settings.FALLBACK_MODEL_NAME,
        google_api_key=api_key,
    )


@lru_cache(maxsize=1)
def chatmodels_with_fallback() -> Runnable:
    """Primary Gemini chat model with automatic fallback to GEMINI_API_KEY_2."""
    return chatmodels().with_fallbacks([fallback_chatmodels()])


@traceable(name="llm.respond", run_type="llm")
def respond(system: str, question: str) -> str:
    configure_langsmith()
    output = chatmodels_with_fallback().invoke(
        [SystemMessage(content=system), HumanMessage(content=question)]
    )
    content = getattr(output, "content", output)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(
            x.get("text", "") for x in content if isinstance(x, dict)
        ).strip()
    return str(content)
