import asyncio
import time

from sqlalchemy import delete
from sqlmodel import col

from app.Customer_support_assistant.main import db
from app.Customer_support_assistant.main.services import memory
from app.database.models import CustomerMemory
from app.database.session import async_session


async def run_memory_tests() -> None:
    # 1. Test Gemini embedding (1024 dims)
    vec = memory.embedding("Where is my e-commerce order?")
    print("Embedding dimension:", len(vec))
    assert len(vec) == memory.DIM, f"Expected {memory.DIM}, got {len(vec)}"

    # 2. Ensure Pinecone index exists and is ready
    idx = memory.index()
    print("Pinecone index ready:", idx)

    # 3. Seed policies from PostgreSQL and query them
    docs = db.policies()
    seeded = memory.seed_policies(docs)
    print("Seeded policies:", seeded)

    # 4. Upsert a test customer memory fact in Supabase with UUID thread_id
    thread_id = memory.create_thread_id()
    await memory.upsert_fact(
        thread_id, "preferred_contact", "email", customer_id="test-customer"
    )

    time.sleep(2)
    policy_hits = memory.search_policies("What is the refund policy?", top_k=2)
    print("Policy search hits:", policy_hits)
    assert len(policy_hits) > 0, "Expected at least 1 policy search result"

    memory_hits = await memory.search_memories(
        thread_id, "contact preferred", top_k=2, customer_id="test-customer"
    )
    print("Memory search hits:", memory_hits)
    assert len(memory_hits) > 0, "Expected at least 1 memory search result"

    # Clean up test memory row from Supabase
    async with async_session() as session:
        await session.execute(
            delete(CustomerMemory).where(col(CustomerMemory.thread_id) == thread_id)
        )
        await session.commit()
    print("ALL_MEMORY_TESTS_PASSED")


if __name__ == "__main__":
    asyncio.run(run_memory_tests())
