import os
import sys
from pathlib import Path

import certifi

# Ensure project root is on sys.path when running `python app/Customer_support_assistant/test.py`
ROOT_DIR = Path(__file__).resolve().parents[2]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from google import genai
from langchain_google_genai import ChatGoogleGenerativeAI, GoogleGenerativeAIEmbeddings
from langsmith import Client as LangSmithClient
from pinecone import Pinecone

from app.Customer_support_assistant.main.config import settings


def test_gemini() -> None:
    print("=== 1. GEMINI AVAILABLE MODELS ===")
    client = genai.Client(api_key=settings.GEMINI_API_KEY)
    chat_models: list[str] = []
    embed_models: list[str] = []
    for model in client.models.list():
        name = model.name or ""
        actions = model.supported_actions or []
        if "generateContent" in actions and "gemini" in name:
            chat_models.append(name)
        if "embedContent" in actions:
            embed_models.append(name)

    print("Chat/LLM models:", chat_models)
    print("Embedding models:", embed_models)

    # Test LangChain ChatGoogleGenerativeAI
    llm_candidates = [
        "gemini-3.5-flash-lite",
        "gemini-3.1-flash-lite",
        "gemini-2.5-flash-lite",
    ]
    chosen_llm = next(
        (m for m in llm_candidates if f"models/{m}" in chat_models),
        "gemini-3.5-flash-lite",
    )
    print(f"Testing ChatGoogleGenerativeAI with: {chosen_llm}")
    llm = ChatGoogleGenerativeAI(
        model=chosen_llm,
        google_api_key=settings.GEMINI_API_KEY,
    )
    response = llm.invoke("Reply with OK in 2 words.")
    print("LLM response:", response.content)

    # Test LangChain GoogleGenerativeAIEmbeddings
    embed_candidates = ["models/gemini-embedding-2", "models/gemini-embedding-001"]
    chosen_embed = next(
        (m for m in embed_candidates if m in embed_models),
        embed_models[0] if embed_models else "models/gemini-embedding-001",
    )
    print(f"Testing GoogleGenerativeAIEmbeddings with: {chosen_embed}")
    embeddings = GoogleGenerativeAIEmbeddings(
        model=chosen_embed,
        google_api_key=settings.GEMINI_API_KEY,
    )
    vector = embeddings.embed_query("Where is my e-commerce order?")
    print(f"Embedding dimension: {len(vector)}")


def test_pinecone() -> None:
    print("\n=== 2. PINECONE CONFIG TEST ===")
    pc = Pinecone(api_key=settings.PINECONE_API_KEY, ssl_ca_certs=certifi.where())
    indexes = [idx["name"] for idx in pc.list_indexes()]
    print("Existing indexes:", indexes)
    print("Configured PINECONE_INDEX:", settings.PINECONE_INDEX)
    if settings.PINECONE_INDEX in indexes:
        desc = pc.describe_index(settings.PINECONE_INDEX)
        print("Index description:", desc.get("dimension"), desc.get("metric"), desc.get("status"))
    else:
        print(
            f"Index '{settings.PINECONE_INDEX}' not created yet "
            f"(cloud={settings.PINECONE_CLOUD}, region={settings.PINECONE_REGION})."
        )


def test_langsmith() -> None:
    print("\n=== 3. LANGSMITH CONFIG TEST ===")
    os.environ["LANGSMITH_TRACING"] = str(settings.LANGSMITH_TRACING).lower()
    os.environ["LANGSMITH_ENDPOINT"] = settings.LANGSMITH_ENDPOINT
    os.environ["LANGSMITH_API_KEY"] = settings.LANGSMITH_API_KEY
    client = LangSmithClient(
        api_key=settings.LANGSMITH_API_KEY,
        api_url=settings.LANGSMITH_ENDPOINT,
    )
    projects = [p.name for p in client.list_projects(limit=5)]
    print("LangSmith connected! Projects (up to 5):", projects)


if __name__ == "__main__":
    for fn in (test_gemini, test_pinecone, test_langsmith):
        try:
            fn()
        except Exception as exc:
            print(f"{fn.__name__} FAILED: {type(exc).__name__}: {exc}")
