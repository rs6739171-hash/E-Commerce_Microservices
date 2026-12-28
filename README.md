# E-Commerce Microservices (Shoply)

An asynchronous e-commerce and AI customer support platform built with **FastAPI**, **SQLModel / SQLAlchemy (AsyncIO)**, **PostgreSQL (Supabase / `asyncpg`)**, **Redis**, **Celery**, **WebSockets**, **Alembic**, **Google ADK**, **NeMo Guardrails**, **Pinecone**, **LangSmith**, and an **Editorial Commerce** **React + TypeScript + Vite + Tailwind CSS** frontend.

---

## Visual Architecture

### 1. System & Microservices Architecture

```mermaid
flowchart TB
    subgraph Client["Frontend (React 19 + TypeScript + Vite + Tailwind v4)"]
        UI["Storefront, Catalog, Cart Drawer, Checkout & Orders"]
        Portals["Seller, Delivery Partner & Admin Consoles"]
        Chat["Ask Support Drawer (AI Chat)"]
    end

    subgraph API["FastAPI Gateway (app/main.py)"]
        MW["CORSMiddleware + X-Process-Time + AppException Handler"]
        Routes["Products, Tags, Reviews, Seller, Partner, Admin, Assistant & WS"]
    end

    subgraph Async["Async Workers & Real-Time"]
        Redis["Redis (DB 0: JWT Blacklist | DB 9: Celery Broker)"]
        Celery["Celery Worker (WSL) + FastMail Jinja2 Templates"]
        WS["WebSocket Manager (/ws/products/{id}, /ws/admin)"]
    end

    subgraph Data["Data & Vector Stores"]
        PG["PostgreSQL / Supabase (Products, Users, Orders, RefundRequests, CustomerMemory)"]
        Pinecone["Pinecone Vector DB (Company Policies RAG)"]
    end

    subgraph AI["AI Customer Support (Google ADK + Guardrails + Tracing)"]
        Rails["NeMo Guardrails (rails.co, config.yml, 500-word limit)"]
        ADK["Google ADK Supervisor + Order / Policy / Refund HITL / Answer Agents"]
        Trace["LangSmith Tracing + Gemini Primary/Fallback Keys"]
    end

    UI -->|REST + Google OAuth| MW
    Portals -->|REST + JWT| MW
    Chat -->|POST /assistant/chat| MW
    UI -.->|Live Updates| WS
    Portals -.->|Live Refresh| WS

    MW --> Routes
    Routes --> PG
    Routes --> Redis
    Routes --> WS
    Routes -->|send_email.delay| Redis --> Celery
    Routes --> Rails --> ADK
    ADK --> PG
    ADK --> Pinecone
    ADK --> Trace
```

### 2. AI Customer Support & HITL Refund Flow

```mermaid
sequenceDiagram
    actor Customer
    participant Guard as NeMo Guardrails
    participant Sup as ADK Supervisor Agent
    participant Order as Order Agent (PostgreSQL)
    participant Policy as Policy Agent (Pinecone)
    participant Refund as Refund & HITL Agent
    actor Manager as Store Manager (Admin UI)

    Customer->>Guard: Message (max 500 words)
    Guard->>Sup: Safe customer query + Supabase thread UUID
    Sup->>Order: get_order_from_db(order_id)
    Order-->>Sup: Order status & amount
    Sup->>Policy: retrieve_company_policies(query)
    Policy-->>Sup: Grounded store policies
    Sup->>Refund: check_refund_eligibility & request_manager_approval
    Refund->>Order: Insert pending RefundRequest + SupportEvent
    Refund-->>Customer: "Pending Store Manager approval (Est. 15-30 mins)"
    Manager->>Order: POST /admin/refund-requests/{id}/decide (Approve/Reject)
    Order-->>Manager: RefundRequest updated & Order.refunded=true
```

### 3. AWS Deployment & CI/CD Architecture (`ap-south-1`)

```mermaid
flowchart LR
    GH["GitHub Actions (ci -> build-and-push -> deploy)"] -->|Push images| ECR["Amazon ECR (shoply-frontend, shoply-backend)"]
    GH -->|SSH + Jump Host| PubEC2

    subgraph VPC["AWS VPC (vpc-06a50bf08238b2546 - 10.0.0.0/16)"]
        subgraph Pub["Public Subnet (subnet-07408813ed5ea5fba)"]
            PubEC2["Frontend EC2 + EIP (13.207.90.77)<br/>Nginx (:80) -> /api/* & /ws/*"]
            NAT["NAT Gateway + EIP"]
        end
        subgraph Priv["Private Subnet (subnet-0959b4e11c03e158b - 10.0.10.0/24)"]
            PrivEC2["Backend EC2 (10.0.10.53)<br/>FastAPI (:8000)"]
        end
    end

    PubEC2 -->|Proxy :8000| PrivEC2
    PrivEC2 -->|Outbound via NAT| Ext["Supabase, Gemini, Pinecone, LangSmith, SMTP"]
    ECR -->|Pull images| PubEC2
    ECR -->|Pull via NAT| PrivEC2
```

---

## Tech Stack

- **Python**: `>=3.13` (managed with `uv`, exported in `requirements.txt`)
- **Backend & Real-Time**: `fastapi[standard]`, `jinja2`, WebSockets, custom `X-Process-Time` middleware, `CORSMiddleware`, centralized `AppException` handlers
- **Database & Migrations**: `sqlmodel`, `sqlalchemy[asyncio]`, `asyncpg`, `alembic` (PostgreSQL / Supabase)
- **Background Queue & Caching**: `celery>=5.7.0`, `asgiref`, `redis` (`redis.asyncio`), `fastapi-mail`
- **Auth & Security**: `pyjwt`, `passlib[bcrypt]`, `bcrypt==4.0.1`, `itsdangerous`, OAuth2 Bearer JWT, Google Identity Services (`GOOGLE_CLIENT_ID`)
- **AI Support & Observability**: `google-adk`, `nemoguardrails`, `langchain`, `langchain-community`, `langchain-google-genai`, `pinecone`, `langsmith`
- **Frontend**: `React 19`, `TypeScript`, `Vite 6`, `Tailwind CSS v4`, `framer-motion`, `sonner`, `lucide-react`
- **Testing & Type Checking**: `pytest`, `httpx`, `ty==1.0.*`

## Project Structure

```text
├── alembic.ini
├── Dockerfile                    # Backend FastAPI container
├── .dockerignore
├── pyproject.toml
├── requirements.txt              # Exported lockfile dependencies (uv export)
├── .github/workflows/
│   └── deploy.yml                # CI/CD: ty check, Vite build, ECR push, EC2 deploy
├── deployment/infra/             # Terraform AWS infra (ECR, VPC subnet, NAT GW, EC2, EIP)
├── frontend/                     # Editorial Commerce React + TypeScript + Vite UI
│   ├── Dockerfile                # Multi-stage Node + Nginx reverse proxy container
│   ├── nginx.conf.template       # Proxies /api/* and /ws/* to private backend EC2
│   ├── index.html
│   └── src/
│       ├── api/client.ts
│       ├── types/
│       └── components/
│           ├── ui/               # Button, Badge, Drawer, Modal, Accordion, Skeleton, ProductCard
│           ├── Navbar.tsx
│           ├── Footer.tsx
│           ├── StorefrontCatalogView.tsx
│           ├── ProductDetailModal.tsx
│           ├── CommandSearchModal.tsx
│           ├── CartDrawer.tsx
│           ├── CheckoutView.tsx
│           ├── OrdersAndTrackView.tsx
│           ├── SupportChatDrawer.tsx
│           ├── SellerPortal.tsx
│           ├── PartnerPortal.tsx
│           ├── AdminPortal.tsx   # Includes HITL Refund Approvals tab
│           └── GoogleSignInButton.tsx
└── app/
    ├── main.py                   # FastAPI app, OpenAPI metadata, CORS, middleware, lifespan
    ├── config.py                 # App, DB, Redis, JWT, Mail, Admin, Google OAuth settings
    ├── utils.py                  # JWT, itsdangerous tokens, Google ID token verification
    ├── core/
    │   ├── exceptions.py         # Centralized AppException hierarchy & FastAPI handlers
    │   ├── security.py           # OAuth2PasswordBearer schemes (Seller, Partner, Admin)
    │   └── ws.py                 # WebSocket ConnectionManager
    ├── database/
    │   ├── models.py             # E-Commerce & Assistant SQLModel tables (incl. CustomerMemory)
    │   ├── session.py            # AsyncEngine, AsyncSession, create_db_tables
    │   └── redis.py              # Redis JTI blacklist helpers (DB 0)
    ├── schema/                   # Pydantic request/response schemas
    ├── services/                 # BaseService, UserService, Admin, Product, Event, Notification, Review
    ├── worker/
    │   └── tasks.py              # Celery app (Redis DB 9) & async_to_sync FastMail tasks
    ├── templates/                # Jinja2 HTML email, tracking, review, and password reset templates
    ├── api/
    │   ├── dependencies.py
    │   ├── routers.py
    │   └── router/               # product, seller, delivery_partner, admin, assistant, ws
    ├── migrations/               # Async Alembic environment & versions
    ├── tests/
    │   └── test_main.py          # End-to-end API tests with DB & Redis cleanup
    └── Customer_support_assistant/
        ├── data/                 # orders.json & policies.json
        ├── rails/                # config.yml & rails.co (Colang 1.0)
        ├── main/
        │   ├── config.py         # Gemini primary/fallback, Pinecone & LangSmith settings
        │   ├── agents/workflow.py# Google ADK Supervisor + Order/Policy/Refund HITL/Answer agents
        │   └── services/         # guardrails.py, llm.py, memory.py, tracing.py, facts.py
        └── test.py
```

## Setup

### 1. Python Environments

On Windows (`.venv-win`):

```powershell
$env:VIRTUAL_ENV = ".venv-win"
uv sync --active
.\.venv-win\Scripts\Activate.ps1
```

*(Or install from `requirements.txt`: `pip install -r requirements.txt`)*

On WSL Ubuntu (for local Redis & Celery worker):

```bash
source ~/.venvs/ecommerce/bin/activate
```

### 2. Configure `.env`

Root `.env`:

```env
APP_NAME=Shoply
APP_DOMAIN=localhost:8000

DATABASE_URL=postgresql://<user>:<password>@<host>:<port>/<db>
DB_HOST=<host>
DB_PORT=5432
DB_NAME=postgres
DB_USER=<user>
DB_PASSWORD=<password>

REDIS_HOST=localhost
REDIS_PORT=6379

JWT_SECRET=<your-jwt-secret>
JWT_ALGORITHM=HS256

MAIL_USERNAME=<your-email>
MAIL_PASSWORD=<your-app-password>
MAIL_FROM=<your-email>
MAIL_FROM_NAME=<display-name>
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587

ADMIN_NAME=Rishabh Shukla
ADMIN_EMAIL=<admin-email>
ADMIN_PASSWORD=<admin-password>

GOOGLE_CLIENT_ID=<google-oauth-web-client-id>

GEMINI_API_KEY=<primary-gemini-key>
GEMINI_API_KEY_2=<fallback-gemini-key>

PINECONE_API_KEY=<pinecone-key>
PINECONE_INDEX=<pinecone-index>
PINECONE_CLOUD=aws
PINECONE_REGION=us-east-1

LANGSMITH_TRACING=true
LANGSMITH_ENDPOINT=https://api.smith.langchain.com
LANGSMITH_API_KEY=<langsmith-key>
LANGSMITH_AGENT_ID=<agent-id>
LANGSMITH_AGENT_ENVIRONMENT=development
```

Frontend `frontend/.env`:

```env
VITE_GOOGLE_CLIENT_ID=<google-oauth-web-client-id>
```

### 3. Database Migrations & Frontend Install

```powershell
.\.venv-win\Scripts\alembic.exe upgrade head
cd frontend; npm install
```

## Running the Application

1. **Redis & Celery Worker (WSL Ubuntu):**
   ```bash
   source ~/.venvs/ecommerce/bin/activate
   sudo service redis-server start
   celery -A app.worker.tasks worker --loglevel=info
   ```
2. **FastAPI Backend (Windows PowerShell):**
   ```powershell
   .\.venv-win\Scripts\fastapi.exe dev app\main.py --host 0.0.0.0 --port 8000
   ```
   - API: `http://localhost:8000`
   - Swagger UI: `http://localhost:8000/docs`
   - ReDoc: `http://localhost:8000/redoc`
3. **Frontend UI (PowerShell):**
   ```powershell
   cd frontend
   npm run dev
   ```
   - UI: `http://localhost:5173`

## Deployed AWS URLs & Terraform

- **Frontend UI:** `http://13.207.90.77`
- **Backend API (via Nginx Reverse Proxy):** `http://13.207.90.77/api`
- **Swagger UI:** `http://13.207.90.77/api/docs`
- **ReDoc:** `http://13.207.90.77/api/redoc`

Terraform (`deployment/infra/`):
```powershell
cd deployment\infra
terraform init
terraform plan
terraform apply
```

## Testing & Verification

```powershell
.\.venv-win\Scripts\ty.exe check app/
.\.venv-win\Scripts\pytest.exe app/tests/test_main.py -v
cd frontend; npm run build
```

## API Endpoints

### Products, Tags & Reviews
- `GET /track?id={uuid}` — Render HTML order tracking page (`track.html`)
- `GET /{id}` — Get product details, timeline, and tags
- `GET /products/{id}/timeline` — Get chronological `ProductEvent` timeline
- `POST /products` — Create product, auto-assign delivery partner, record `placed` event, queue email *(Seller)*
- `PATCH /products?id={uuid}` — Update status/location/description, queue email, broadcast WebSocket event *(Delivery Partner)*
- `DELETE /products/?id={uuid}` — Delete product and cascade events/reviews *(Seller)*
- `GET /products/tag`, `POST /products/tag`, `DELETE /products/tag` — List, attach, and detach product tags
- `GET /review?token=...` & `POST /review?token=...` — Render and submit customer product review

### Seller (`/seller`) & Delivery Partner (`/partner`)
- `POST /*/signup`, `GET /*/verify`, `POST /*/login`, `POST /*/google-login`, `GET /*/dashboard`, `GET /*/logout`, `GET /*/forgot_password`, `GET /*/reset_password_form`, `POST /*/reset_password`
- `PATCH /partner/profile` — Update serviceable zip codes and max handling capacity

### Admin (`/admin`) & AI Assistant (`/assistant`)
- `POST /admin/login`, `POST /admin/google-login`, `GET /admin/logout`, `GET /admin/dashboard`, `GET /admin/products`, `GET /admin/sellers`, `GET /admin/partners`, `GET /admin/reviews`
- `GET /admin/refund-requests` & `POST /admin/refund-requests/{refund_request_id}/decide` — List and approve/reject Store Manager HITL refund requests
- `POST /assistant/chat` — Guarded Google ADK customer support chat with LangSmith tracing and HITL waiting time

### WebSockets
- `WS /ws/products/{product_id}` — Live product status & timeline updates
- `WS /ws/admin?token={jwt}` — Live store-wide event stream for the Admin console
