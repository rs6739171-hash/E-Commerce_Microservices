# E-Commerce Microservices

An asynchronous e-commerce backend built with **FastAPI**, **SQLModel / SQLAlchemy (AsyncIO)**, **PostgreSQL (`asyncpg`)**, **Redis**, and **Alembic**, managed with **uv** and type-checked with **ty**.

## Tech Stack

- **Python**: `>=3.13`
- **Package Manager**: `uv`
- **Web Framework**: `fastapi[standard]`
- **ORM & Database**: `sqlmodel`, `sqlalchemy[asyncio]`, `asyncpg` (PostgreSQL / Supabase)
- **Migrations**: `alembic` (async PostgreSQL configuration)
- **Caching / Token Blacklist**: `redis` (`redis.asyncio`)
- **Authentication & Security**: `pyjwt`, `passlib[bcrypt]`, `bcrypt==4.0.1`, OAuth2 Bearer JWT
- **Configuration**: `pydantic-settings` (loads from `.env`)
- **Type Checker**: `ty==1.0.*`

## Project Structure

```text
├── alembic.ini
├── pyproject.toml
├── .env                          # Local environment variables (gitignored)
└── app/
    ├── main.py                   # FastAPI app & lifespan initialization
    ├── config.py                 # Pydantic Settings (DB, Redis, JWT)
    ├── utils.py                  # JWT generation & decoding helpers
    ├── core/
    │   └── security.py           # OAuth2PasswordBearer schemes (Seller & Delivery Partner)
    ├── database/
    │   ├── models.py             # SQLModel tables: Product, Seller, DeliveryPartner
    │   ├── session.py            # AsyncEngine, AsyncSession, create_db_tables
    │   └── redis.py              # Redis JTI blacklist helpers
    ├── schema/
    │   ├── products.py           # ProductCreate, ProductRead, ProductUpdate
    │   ├── seller.py             # SellerCreate, SellerRead
    │   └── delivery_partner.py   # DeliveryPartnerCreate, DeliveryPartnerRead, DeliveryPartnerUpdate
    ├── services/
    │   ├── base.py               # Generic BaseService & UserService
    │   ├── product.py            # ProductService(BaseService[Product])
    │   ├── seller.py             # SellerService(UserService[Seller])
    │   └── delivery_partner.py   # DeliveryPartnerService(UserService[DeliveryPartner])
    ├── api/
    │   ├── dependencies.py       # Service, token, and current-user dependencies
    │   ├── routers.py            # Aggregates product, seller, and delivery_partner routers
    │   └── router/
    │       ├── product.py        # Product endpoints
    │       ├── seller.py         # Seller auth & dashboard endpoints
    │       └── delivery_partner.py # Delivery Partner auth, dashboard & profile endpoints
    └── migrations/
        ├── env.py                # Async Alembic environment using settings.POSTGRES_URL
        ├── script.py.mako
        └── versions/             # Alembic revision history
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

Create a `.env` file in the project root with your PostgreSQL, Redis, and JWT credentials:

```env
DATABASE_URL=postgresql://<user>:<password>@<host>:<port>/<db>
DB_HOST=<host>
DB_PORT=5432
DB_NAME=postgres
DB_USER=<user>
DB_PASSWORD=<password>
REDIS_URL=redis://default:<password>@<redis-host>:<redis-port>
JWT_SECRET=<your-jwt-secret>
JWT_ALGORITHM=HS256
```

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
- `GET /{id}` — Get a product by UUID
- `POST /products` — Create a product *(requires authenticated Seller)*
- `PATCH /products` — Partially update a product by `id` *(requires authenticated Seller)*
- `DELETE /products/` — Delete a product by `id` *(requires authenticated Seller)*

### Seller (`/seller`)
- `POST /seller/signup` — Register a new seller
- `POST /seller/login` — Authenticate seller and return JWT access token
- `GET /seller/dashboard` — Get current seller details *(requires Bearer token)*
- `GET /seller/logout` — Blacklist current JWT (`jti`) in Redis

### Delivery Partner (`/partner`)
- `POST /partner/signup` — Register a new delivery partner
- `POST /partner/login` — Authenticate delivery partner and return JWT access token
- `GET /partner/dashboard` — Get current delivery partner profile *(requires Bearer token)*
- `PATCH /partner/profile` — Update `serviceable_zipcode` or `max_handling_capacity` *(requires Bearer token)*
- `GET /partner/logout` — Blacklist current JWT (`jti`) in Redis
