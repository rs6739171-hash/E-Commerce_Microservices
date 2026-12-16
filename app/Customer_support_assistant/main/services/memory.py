from app.Customer_support_assistant.main.config import settings
import hashlib, json, time
from functools import lru_cache
import certifi
from google import genai
from google.genai import types
from pinecone import Pinecone, ServerlessSpec

DIM= 1024

@lru_cache
def client():
    if not settings.PINECONE_API_KEY:
        raise RuntimeError("PInecone api key is required")
    return Pinecone(api_key=settings.PINECONE_API_KEY, ssl_ca_certs=certifi.where())

def ensure_index():
    pc=client()
    if settings.PINECONE_INDEX not in pc.list_indexes().names():
        pc.create_index(name=settings.PINECONE_INDEX,dimension = DIM,metric='cosine',
        spec=ServerlessSpec(cloud=settings.PINECONE_CLOUD,region=settings.PINECONE_REGION))

    for _ in range(60):
        info = pc.describe_index(settings.PINECONE_INDEX)
        if info.dimension !=DIM:
            raise RuntimeError(f'Pinecone index has dimension {info.dimension}; expected {DIM}')
        if info.status.get('ready'):
            return pc.Index(settings.PINECONE_INDEX)
        time.sleep(2)

    raise RuntimeError('Pinecone index is not ready with 120 seconds')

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
        idx.upsert(vectors=[{'id': str(doc['id']), 'values': embedding(content),
                             'metadata': {'text': content, 'title': doc['title']}}], namespace='company-policy')
    return {'indexed': len(docs), 'namespace': 'company-policy'}

def search_policies(question, top_k=4):
    result = index().query(vector=embedding(question), top_k=top_k, include_metadata=True,
                           namespace='company-policy')
    return [m.metadata['text'] for m in result.matches if m.metadata and m.metadata.get('text')]

def upsert_fact(thread_id, key, value):
    """Stable vector ID overwrites old preference when updated; scoped by thread."""
    text = f'{key}: {value}'
    vector_id = hashlib.sha256(f'{thread_id}:{key}'.encode()).hexdigest()
    index().upsert(vectors=[{'id': vector_id, 'values': embedding(text),
                             'metadata': {'text': text, 'thread_id': thread_id, 'key': key}}],
                   namespace='customer-memory')

def search_memories(thread_id, question, top_k=5):
    result = index().query(vector=embedding(question), top_k=top_k, include_metadata=True,
                           namespace='customer-memory', filter={'thread_id': {'$eq': thread_id}})
    return [m.metadata['text'] for m in result.matches if m.metadata and m.metadata.get('text')]