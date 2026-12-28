from functools import lru_cache
import os
from pathlib import Path
from typing import Any

os.environ.setdefault("NEMOGUARDRAILS_LLM_FRAMEWORK", "langchain")

from nemoguardrails import LLMRails, RailsConfig

from app.Customer_support_assistant.main.config import settings
from app.Customer_support_assistant.main.services.tracing import (
    configure_langsmith,
    traceable,
)

RAILS_DIR = Path(__file__).resolve().parents[2] / "rails"
MAX_USER_WORDS = 500


@lru_cache(maxsize=1)
def get_rails() -> LLMRails:
    """Load and cache the primary NeMo Guardrails runtime."""
    os.environ.setdefault("NEMOGUARDRAILS_LLM_FRAMEWORK", "langchain")
    if settings.GEMINI_API_KEY:
        os.environ["GOOGLE_API_KEY"] = settings.GEMINI_API_KEY
    config = RailsConfig.from_path(str(RAILS_DIR))
    return LLMRails(config=config)


@lru_cache(maxsize=1)
def get_fallback_rails() -> LLMRails:
    """Load and cache the fallback NeMo Guardrails runtime using GEMINI_API_KEY_2."""
    os.environ.setdefault("NEMOGUARDRAILS_LLM_FRAMEWORK", "langchain")
    fallback_key = settings.GEMINI_API_KEY_2.strip() or settings.GEMINI_API_KEY
    if fallback_key:
        os.environ["GOOGLE_API_KEY"] = fallback_key
    config = RailsConfig.from_path(str(RAILS_DIR))
    for model in config.models:
        if model.type == "main":
            model.model = settings.FALLBACK_MODEL_NAME
    return LLMRails(config=config)


@traceable(name="guardrails.check_guardrails", run_type="chain")
async def check_guardrails(
    user_message: str,
    history: list[dict[str, str]] | None = None,
) -> dict[str, Any]:
    """Run input/output NeMo Guardrails with fallback to GEMINI_API_KEY_2 on failure."""
    configure_langsmith()
    if len(user_message.split()) > MAX_USER_WORDS:
        return {
            "content": (
                "Your message is a bit too long for me to process at once "
                "(please keep it under 500 words). Could you share a shorter "
                "summary along with your order ID so I can help?"
            ),
            "raw": {"blocked": True, "reason": "max_words_exceeded"},
        }

    messages: list[dict[str, str]] = [
        *(history or []),
        {"role": "user", "content": user_message},
    ]
    try:
        result = await get_rails().generate_async(messages=messages)
    except Exception:
        if not settings.GEMINI_API_KEY_2.strip():
            raise
        os.environ["GOOGLE_API_KEY"] = settings.GEMINI_API_KEY_2.strip()
        result = await get_fallback_rails().generate_async(messages=messages)

    if isinstance(result, dict):
        content = str(result.get("content", ""))
        return {"content": content, "raw": result}
    return {"content": str(result), "raw": result}


async def run_with_guardrails(
    user_message: str,
    history: list[dict[str, str]] | None = None,
) -> str:
    """Return the guarded assistant response text for a user message."""
    res = await check_guardrails(user_message=user_message, history=history)
    return str(res["content"])


