from collections.abc import Callable
from functools import lru_cache
import os
from typing import Any, Literal, TypeVar, cast

from langsmith import Client, traceable as _ls_traceable

from app.Customer_support_assistant.main.config import settings

F = TypeVar("F", bound=Callable[..., Any])


def traceable(
    name: str,
    run_type: Literal[
        "tool", "chain", "llm", "retriever", "embedding", "prompt", "parser"
    ] = "chain",
) -> Callable[[F], F]:
    """Typed wrapper around langsmith.traceable preserving async/sync signatures."""

    def decorator(fn: F) -> F:
        return cast(F, _ls_traceable(name=name, run_type=run_type)(fn))

    return decorator


def configure_langsmith() -> bool:
    """Populate LangSmith environment variables from settings and return enabled status."""
    enabled = bool(settings.LANGSMITH_TRACING and settings.LANGSMITH_API_KEY.strip())
    os.environ["LANGSMITH_TRACING"] = "true" if enabled else "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "true" if enabled else "false"

    if settings.LANGSMITH_ENDPOINT:
        os.environ["LANGSMITH_ENDPOINT"] = settings.LANGSMITH_ENDPOINT
    if settings.LANGSMITH_API_KEY:
        os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    if settings.LANGSMITH_AGENT_ID:
        os.environ["LANGSMITH_AGENT_ID"] = settings.LANGSMITH_AGENT_ID
    if settings.LANGSMITH_AGENT_ENVIRONMENT:
        os.environ["LANGSMITH_AGENT_ENVIRONMENT"] = settings.LANGSMITH_AGENT_ENVIRONMENT

    project = settings.LANGSMITH_PROJECT.strip() or settings.LANGSMITH_AGENT_ID
    if project:
        os.environ["LANGSMITH_PROJECT"] = project
    return enabled


@lru_cache(maxsize=1)
def get_langsmith_client() -> Client | None:
    """Return a cached LangSmith Client when tracing credentials are configured."""
    if not configure_langsmith():
        return None
    return Client(
        api_url=settings.LANGSMITH_ENDPOINT,
        api_key=settings.LANGSMITH_API_KEY,
    )


__all__ = ["configure_langsmith", "get_langsmith_client", "traceable"]
