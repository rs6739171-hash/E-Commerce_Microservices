# AI Customer Support Assistant — Database & Architecture Plan

This document outlines how the raw PostgreSQL tables and data-access helpers in `app/Customer_support_assistant/main/db.py` will be converted into **SQLModel** models, connected to the existing `app/database/` + **Alembic** migration pipeline, and structured cleanly for the AI Customer Support Assistant.

---

## 1. High-Level Architecture

```text
app/
├── database/
│   ├── models.py                # Existing e-commerce tables + Assistant SQLModel tables
│   └── session.py               # AsyncEngine + AsyncSession (asyncpg -> Supabase PostgreSQL)
├── migrations/
│   └── versions/                # Alembic migrations (tables created via `alembic upgrade head`)
├── schema/
│   └── assistant.py             # Pydantic request/response schemas (Orders, Refunds, Chat, Memory, KB)
└── Customer_support_assistant/
    ├── data/
    │   ├── orders.json          # Seed data for `orders`
    │   └── policies.json        # Seed data for `knowledge_documents`
    └── main/
        ├── config.py            # Assistant settings (DB, Redis, Pinecone, Gemini, LangSmith)
        ├── db.py                # Async/sync repository & idempotent seed helpers (no raw DDL)
        ├── agents/workflow.py   # LangGraph customer support workflow
        └── services/            # LLM, Guardrails, Memory, Facts
```

### Entity Relationship Diagram

```mermaid
erDiagram
    orders {
        text id PK
        text customer
        text status
        numeric amount
        boolean delivered
        boolean refunded
    }

    refund_requests {
        uuid id PK
        text thread_id
        text order_id FK
        text decision
        numeric amount
        timestamptz created_at
        timestamptz decided_at
    }

    events {
        uuid id PK
        text thread_id
        text kind
        jsonb detail
        timestamptz created_at
    }

    messages {
        uuid id PK
        text thread_id
        text role
        text content
        timestamptz created_at
    }

    memory_facts {
        text thread_id PK
        text key PK
        text value
        timestamptz updated_at
    }

    knowledge_documents {
        text id PK
        text title
        text body
        timestamptz created_at
    }

    orders ||--o{ refund_requests : "has many"
```

---

## 2. Raw SQL → SQLModel Table Mapping (`app/database/models.py`)

Each `CREATE TABLE IF NOT EXISTS ...` statement in `app/Customer_support_assistant/main/db.py` maps to a `SQLModel(..., table=True)` class using the exact same patterns already used in `app/database/models.py` (`postgresql.UUID`, `postgresql.TIMESTAMP(timezone=True)`, `Relationship`, `sa_relationship_kwargs={"lazy": "selectin"}`):

| Raw SQL Table | SQLModel Class | Key Types & Constraints | Relationships / Notes |
|---|---|---|---|
| `orders` | `Order` | `id: str` (PK), `customer: str \| None`, `status: str \| None`, `amount: Decimal` (`Numeric(12, 2)`), `delivered: bool = False`, `refunded: bool = False` | `refund_requests: list["RefundRequest"]` (`back_populates="order"`) |
| `refund_requests` | `RefundRequest` | `id: UUID` (PK, `uuid4`), `thread_id: str`, `order_id: str` (`foreign_key="orders.id"`), `decision: str` (default `"pending"`), `amount: Decimal` (`Numeric(12, 2)`), `created_at: datetime`, `decided_at: datetime \| None` | `order: Order` (`back_populates="refund_requests"`) |
| `events` | `SupportEvent` | `id: UUID` (PK, `uuid4`), `thread_id: str \| None`, `kind: str \| None`, `detail: dict[str, Any] \| None` (`sa_type=postgresql.JSONB`), `created_at: datetime` | Named `SupportEvent` in Python to avoid colliding with `ProductEvent` |
| `messages` | `SupportMessage` | `id: UUID` (PK, `uuid4`), `thread_id: str \| None`, `role: str \| None`, `content: str \| None`, `created_at: datetime` | Indexed/queried by `thread_id` and `created_at` |
| `memory_facts` | `MemoryFact` | `thread_id: str` (PK), `key: str` (PK), `value: str`, `updated_at: datetime` | Composite primary key `(thread_id, key)` via `primary_key=True` on both fields |
| `knowledge_documents` | `KnowledgeDocument` | `id: str` (PK), `title: str \| None`, `body: str \| None`, `created_at: datetime` | Seeded from `data/policies.json` |

---

## 3. Connections & Integration Details

1. **Table Connection (`orders` ↔ `refund_requests`)**
   - `RefundRequest.order_id` uses `Field(foreign_key="orders.id")` to enforce referential integrity in PostgreSQL.
   - Bidirectional `Relationship` with `sa_relationship_kwargs={"lazy": "selectin"}` enables async access to `order.refund_requests` and `refund_request.order`.
   - Optional future link: `Order` can later add a nullable `seller_id` or `product_id` foreign key when connecting the assistant to the live e-commerce catalog, without breaking existing seeded `orders.json` records.

2. **Schema Placement (`app/schema/assistant.py`)**
   - Add Pydantic schemas (`OrderRead`, `RefundRequestRead`, `SupportMessageRead`, `MemoryFactRead`, `KnowledgeDocumentRead`) with `ConfigDict(from_attributes=True)` for API responses and agent tool outputs.

3. **Fixing `app/Customer_support_assistant/main/db.py`**
   - Remove raw `CREATE TABLE IF NOT EXISTS ...` DDL from `init()` (Alembic will manage schema creation and updates).
   - Fix `settings.database_url` → `settings.DATABASE_URL` (from `app.Customer_support_assistant.main.config`) so `connect()` works with the current `Settings` class.
   - Keep `init()` focused on idempotent seeding of `orders.json` and `policies.json` (`ON CONFLICT (id) DO NOTHING`).

4. **Alembic Migration**
   - Because `app/migrations/env.py` already imports `app.database.models`, adding the SQLModel classes to `app/database/models.py` lets us run:
     - `alembic revision --autogenerate -m "add customer support assistant tables"`
     - `alembic upgrade head`
     - `alembic check`

---

## 4. Approval Checklist

Before applying these changes, please confirm:
1. Keep the 6 assistant SQLModel classes directly in `app/database/models.py` (or in `app/database/assistant_models.py` and re-exported in `app/database/models.py`)?
2. Connect `refund_requests.order_id` → `orders.id` with a foreign key constraint?
3. Proceed with creating the SQLModel models, `app/schema/assistant.py`, updating `db.py`, and running the Alembic migration?
