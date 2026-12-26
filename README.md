# E-Commerce Microservices

An asynchronous e-commerce backend built with **FastAPI**, **SQLModel / SQLAlchemy (AsyncIO)**, **PostgreSQL (`asyncpg`)**, **Redis**, **Alembic**, and **FastAPI-Mail**, managed with **uv** and type-checked with **ty**.

## Tech Stack

- **Python**: `>=3.13`
- **Package Manager**: `uv`
- **Web Framework**: `fastapi[standard]`, `jinja2`
- **ORM & Database**: `sqlmodel`, `sqlalchemy[asyncio]`, `asyncpg` (PostgreSQL / Supabase)
- **Migrations**: `alembic` (async PostgreSQL configuration)
- **Caching / Token Blacklist**: `redis` (`redis.asyncio`)
- **Authentication & Security**: `pyjwt`, `passlib[bcrypt]`, `bcrypt==4.0.1`, `itsdangerous` (salted timed tokens for email verification & password reset), OAuth2 Bearer JWT
- **Email Notifications**: `fastapi-mail`, `aiosmtplib` (background Jinja2 HTML emails)
- **AI Customer Support Assistant (in progress)**: `langgraph`, `langchain-core`, `langchain-google-genai`, `pinecone`, `langsmith`, `psycopg`
- **Configuration**: `pydantic-settings` (loads from `.env`)
- **Type Checker**: `ty==1.0.*`

## Project Structure

```text
├── alembic.ini
├── pyproject.toml
├── requirements.txt
├── docs/
│   └── assistant_architecture.md # Architecture plan for AI assistant tables
└── app/
    ├── main.py                   # FastAPI app & lifespan initialization
    ├── config.py                 # Pydantic Settings (App, DB, Redis, JWT, Mail)
    ├── utils.py                  # JWT & salted itsdangerous URL-safe token helpers
    ├── core/
    │   └── security.py           # OAuth2PasswordBearer schemes (Seller & Delivery Partner)
    ├── database/
    │   ├── models.py             # SQLModel tables (Product, ProductEvent, Seller, DeliveryPartner, Assistant tables)
    │   ├── session.py            # AsyncEngine, AsyncSession, create_db_tables
    │   └── redis.py              # Redis JTI blacklist helpers
    ├── schema/
    │   ├── products.py           # ProductCreate, ProductRead, ProductUpdate
    │   ├── product_events.py     # ProductEventCreate, ProductEventRead
    │   ├── seller.py             # SellerCreate, SellerRead
    │   ├── delivery_partner.py   # DeliveryPartnerCreate, DeliveryPartnerRead, DeliveryPartnerUpdate
    │   └── assistant.py          # Schemas for Orders, Refunds, Events, Messages, Memory, KB
    ├── services/
    │   ├── base.py               # Generic BaseService & UserService (auth, email verify, password reset)
    │   ├── product.py            # ProductService(BaseService[Product])
    │   ├── product_event.py      # ProductEventService (timeline + email notifications)
    │   ├── notification.py       # NotificationService (FastMail + Jinja2 templates + BackgroundTasks)
    │   ├── seller.py             # SellerService(UserService[Seller])
    │   └── delivery_partner.py   # DeliveryPartnerService(UserService[DeliveryPartner])
    ├── templates/
    │   ├── mail_placed.html
    │   ├── mail_in_transit.html
    │   ├── mail_out_for_delivery.html
    │   ├── mail_delivered.html
    │   ├── mail_email_verify.html
    │   ├── mail_password_reset.html
    │   ├── reset_password.html
    │   ├── reset_password_result.html
    │   └── track.html
    ├── api/
    │   ├── dependencies.py       # Service, token, background-task, and current-user dependencies
    │   ├── routers.py            # Aggregates product, seller, and delivery_partner routers
    │   └── router/
    │       ├── product.py        # Product, timeline & HTML tracking endpoints
    │       ├── seller.py         # Seller auth, verification, password reset & dashboard endpoints
    │       └── delivery_partner.py # Delivery Partner auth, verification, password reset & profile endpoints
    ├── migrations/
    │   ├── env.py                # Async Alembic environment using settings.POSTGRES_URL
    │   ├── script.py.mako
    │   └── versions/             # Alembic revision history
    └── Customer_support_assistant/ # AI Customer Support Assistant module & seed data
```

## Setup

### 1. Install dependencies

```powershell
uv sync
```

Activate the virtual environment (PowerShell):

```powershell
.venv\Scripts\Activate.ps1
```

### 2. Configure `.env`

Create a `.env` file in the project root with your PostgreSQL, Redis, JWT, and SMTP credentials:

```env
APP_NAME=Shoply
APP_DOMAIN=localhost:8000

DATABASE_URL=postgresql://<user>:<password>@<host>:<port>/<db>
DB_HOST=<host>
DB_PORT=5432
DB_NAME=postgres
DB_USER=<user>
DB_PASSWORD=<password>
REDIS_URL=redis://default:<password>@<redis-host>:<redis-port>

JWT_SECRET=<your-jwt-secret>
JWT_ALGORITHM=HS256

MAIL_USERNAME=<your-email>
MAIL_PASSWORD=<your-app-password>
MAIL_FROM=<your-email>
MAIL_FROM_NAME=<display-name>
MAIL_SERVER=smtp.gmail.com
MAIL_PORT=587
```

*(Optional AI assistant variables: `GEMINI_API_KEY`, `PINECONE_API_KEY`, `PINECONE_INDEX`, `PINECONE_CLOUD`, `PINECONE_REGION`, `LANGSMITH_TRACING`, `LANGSMITH_ENDPOINT`, `LANGSMITH_API_KEY`.)*

### 3. Run Database Migrations

Apply existing Alembic migrations to PostgreSQL:

```powershell
uv run alembic upgrade head
```

Generate a new migration after updating `app/database/models.py`:

```powershell
uv run alembic revision --autogenerate -m "describe your change"
```

Verify schema alignment:

```powershell
uv run alembic check
```

## Running the Server

```powershell
uv run fastapi dev
```

- API server: `http://127.0.0.1:8000`
- Interactive Swagger docs: `http://127.0.0.1:8000/docs`

## Type Checking

```powershell
uv run ty check
```

## API Endpoints

### Products
- `GET /track?id={uuid}` — Render HTML order tracking page (`track.html`)
- `GET /{id}` — Get a product by UUID (includes `timeline` events)
- `GET /products/{id}/timeline` — Get sorted `ProductEvent` timeline for a product
- `POST /products` — Create a product, auto-assign a delivery partner, record `placed` event, and send confirmation email *(requires authenticated Seller)*
- `PATCH /products?id={uuid}` — Update product/delivery status, record `ProductEvent`, and email status update *(requires assigned Delivery Partner)*
- `DELETE /products/?id={uuid}` — Delete a product and cascade-delete its events *(requires authenticated Seller)*

### Seller (`/seller`)
- `POST /seller/signup` — Register a new seller and send verification email in background
- `GET /seller/verify?token=...` — Verify seller email (`itsdangerous` token)
- `POST /seller/login` — Authenticate verified seller (`403` if unverified) and return JWT access token
- `GET /seller/dashboard` — Get current seller details *(requires Bearer token)*
- `GET /seller/logout` — Blacklist current JWT (`jti`) in Redis
- `GET /seller/forgot_password?email=...` — Send password reset email (`salt="password-reset"`)
- `GET /seller/reset_password_form?token=...` — Render HTML password reset form
- `POST /seller/reset_password?token=...` — Validate token, hash new password, and render result page

### Delivery Partner (`/partner`)
- `POST /partner/signup` — Register a new delivery partner and send verification email in background
- `GET /partner/verify?token=...` — Verify delivery partner email (`itsdangerous` token)
- `POST /partner/login` — Authenticate verified delivery partner (`403` if unverified) and return JWT access token
- `GET /partner/dashboard` — Get current delivery partner profile *(requires Bearer token)*
- `PATCH /partner/profile` — Update `serviceable_zipcode` or `max_handling_capacity` *(requires Bearer token)*
- `GET /partner/logout` — Blacklist current JWT (`jti`) in Redis
- `GET /partner/forgot_password?email=...` — Send password reset email (`salt="password-reset"`)
- `GET /partner/reset_password_form?token=...` — Render HTML password reset form
- `POST /partner/reset_password?token=...` — Validate token, hash new password, and render result page
