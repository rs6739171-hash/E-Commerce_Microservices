import time

from app.Customer_support_assistant.main import db
from app.Customer_support_assistant.main.services import memory


def run_memory_tests() -> None:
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

    # 4. Upsert a test customer memory fact
    memory.upsert_fact("test-thread-1", "preferred_contact", "email")

    # Wait briefly for Pinecone eventual consistency before querying
    time.sleep(2)
    policy_hits = memory.search_policies("What is the refund policy?", top_k=2)
    print("Policy search hits:", policy_hits)
    assert len(policy_hits) > 0, "Expected at least 1 policy search result"

    memory_hits = memory.search_memories("test-thread-1", "how to contact customer?", top_k=2)
    print("Memory search hits:", memory_hits)
    assert len(memory_hits) > 0, "Expected at least 1 memory search result"

    # Clean up test memory vector from Pinecone
    import hashlib
    test_vec_id = hashlib.sha256(b"test-thread-1:preferred_contact").hexdigest()
    idx.delete(ids=[test_vec_id], namespace="customer-memory")
    print("ALL_MEMORY_TESTS_PASSED")


if __name__ == "__main__":
    run_memory_tests()
