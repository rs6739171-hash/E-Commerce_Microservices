from datetime import datetime, timezone
from functools import lru_cache
import time
from uuid import UUID, uuid4

import certifi
from google import genai
from google.genai import types
from pinecone import Pinecone, ServerlessSpec
from sqlmodel import col, select

from app.Customer_support_assistant.main.config import settings
from app.database.models import CustomerMemory
from app.database.session import async_session

DIM = 1024


@lru_cache
def client():
    if not settings.PINECONE_API_KEY:
        raise RuntimeError("Pinecone api key is required")
    return Pinecone(api_key=settings.PINECONE_API_KEY, ssl_ca_certs=certifi.where())


def ensure_index():
    pc = client()
    if settings.PINECONE_INDEX not in pc.list_indexes().names():
        pc.create_index(
            name=settings.PINECONE_INDEX,
            dimension=DIM,
            metric="cosine",
            spec=ServerlessSpec(
                cloud=settings.PINECONE_CLOUD, region=settings.PINECONE_REGION
            ),
        )

    for _ in range(60):
        info = pc.describe_index(settings.PINECONE_INDEX)
        if info.dimension != DIM:
            raise RuntimeError(
                f"Pinecone index has dimension {info.dimension}; expected {DIM}"
            )
        if info.status.get("ready"):
            return pc.Index(settings.PINECONE_INDEX)
        time.sleep(2)

    raise RuntimeError("Pinecone index is not ready within 120 seconds")


@lru_cache(maxsize=1)
def index():
    return ensure_index()


@lru_cache(maxsize=1)
def _genai_client() -> genai.Client:
    return genai.Client(api_key=settings.GEMINI_API_KEY)


def embedding(text: str) -> list[float]:
    response = _genai_client().models.embed_content(
        model=settings.EMBEDDING_MODEL,
        contents=text,
        config=types.EmbedContentConfig(output_dimensionality=DIM),
    )
    if not response.embeddings or response.embeddings[0].values is None:
        raise RuntimeError("Failed to generate embedding from Gemini")
    return list(response.embeddings[0].values)


def seed_policies(docs):
    idx = index()
    for doc in docs:
        content = f"{doc['title']}\n{doc['body']}"
        idx.upsert(
            vectors=[
                {
                    "id": str(doc["id"]),
                    "values": embedding(content),
                    "metadata": {"text": content, "title": doc["title"]},
                }
            ],
            namespace="company-policy",
        )
    return {"indexed": len(docs), "namespace": "company-policy"}


def search_policies(question, top_k=4):
    result = index().query(
        vector=embedding(question),
        top_k=top_k,
        include_metadata=True,
        namespace="company-policy",
    )
    return [
        m.metadata["text"]
        for m in result.matches
        if m.metadata and m.metadata.get("text")
    ]


def create_thread_id() -> UUID:
    """Generate a new UUID thread identifier for a customer chat session."""
    return uuid4()


def _normalize_thread_id(thread_id: UUID | str) -> UUID:
    return thread_id if isinstance(thread_id, UUID) else UUID(str(thread_id))


async def upsert_fact(
    thread_id: UUID | str,
    key: str,
    value: str,
    customer_id: str = "anonymous",
) -> CustomerMemory:
    """Insert or update a customer memory fact in Supabase for a chat session thread UUID."""
    resolved_thread = _normalize_thread_id(thread_id)
    now = datetime.now(timezone.utc)
    async with async_session() as session:
        existing = await session.scalar(
            select(CustomerMemory).where(
                col(CustomerMemory.thread_id) == resolved_thread,
                col(CustomerMemory.customer_id) == customer_id,
                col(CustomerMemory.key) == key,
            )
        )
        if existing is not None:
            existing.value = value
            existing.updated_at = now
            session.add(existing)
            await session.commit()
            await session.refresh(existing)
            return existing

        memory = CustomerMemory(
            id=uuid4(),
            thread_id=resolved_thread,
            customer_id=customer_id,
            key=key,
            value=value,
            created_at=now,
            updated_at=now,
        )
        session.add(memory)
        await session.commit()
        await session.refresh(memory)
        return memory


async def get_thread_memories(
    thread_id: UUID | str,
    customer_id: str | None = None,
) -> list[CustomerMemory]:
    """Return all stored facts for a given chat session thread UUID."""
    resolved_thread = _normalize_thread_id(thread_id)
    async with async_session() as session:
        stmt = select(CustomerMemory).where(
            col(CustomerMemory.thread_id) == resolved_thread
        )
        if customer_id is not None:
            stmt = stmt.where(col(CustomerMemory.customer_id) == customer_id)
        stmt = stmt.order_by(col(CustomerMemory.updated_at).desc())
        result = await session.execute(stmt)
        return list(result.scalars().all())


async def search_memories(
    thread_id: UUID | str,
    question: str,
    top_k: int = 5,
    customer_id: str | None = None,
) -> list[str]:
    """Retrieve matching customer memory facts for a chat session from Supabase."""
    memories = await get_thread_memories(thread_id=thread_id, customer_id=customer_id)
    tokens = [t.lower() for t in question.split() if len(t) > 2]
    if tokens:
        matched = [
            m
            for m in memories
            if any(tok in m.key.lower() or tok in m.value.lower() for tok in tokens)
        ]
        ordered = matched or memories
    else:
        ordered = memories
    return [f"{m.key}: {m.value}" for m in ordered[:top_k]]
