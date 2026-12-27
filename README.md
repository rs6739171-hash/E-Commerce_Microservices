# E-Commerce Microservices (Shoply)

An asynchronous e-commerce platform built with **FastAPI**, **SQLModel / SQLAlchemy (AsyncIO)**, **PostgreSQL (`asyncpg`)**, **Redis**, **Celery**, **WebSockets**, **Alembic**, **FastAPI-Mail**, and a **React + TypeScript + Vite** frontend, managed with **uv** and type-checked with **ty**.

## Tech Stack

- **Python**: `>=3.13`
- **Package Manager**: `uv` (Windows `.venv-win` + WSL `~/.venvs/ecommerce` for Celery & local Redis)
- **Web Framework**: `fastapi[standard]`, `jinja2`, WebSockets, custom `X-Process-Time` middleware, `CORSMiddleware`
- **ORM & Database**: `sqlmodel`, `sqlalchemy[asyncio]`, `asyncpg` (PostgreSQL)
- **Migrations**: `alembic` (async PostgreSQL configuration)
- **Background Queue & Caching**: `celery>=5.7.0`, `asgiref`, `redis` (`redis.asyncio`)
- **Authentication & Security**: `pyjwt`, `passlib[bcrypt]`, `bcrypt==4.0.1`, `itsdangerous` (salted timed tokens), OAuth2 Bearer JWT, Google Identity Services (`GOOGLE_CLIENT_ID`)
- **Error Handling & Docs**: Centralized `AppException` handlers (`app/core/exceptions.py`), OpenAPI metadata & `openapi_tags`
- **Email Notifications**: `fastapi-mail`, `aiosmtplib` (Celery-dispatched Jinja2 HTML emails)
- **Frontend**: `React 19`, `TypeScript`, `Vite 6`, `lucide-react` (`frontend/`)
- **Testing & Type Checking**: `pytest`, `httpx`, `ty==1.0.*`
- **AI Customer Support Assistant (in progress)**: `langgraph`, `langchain-core`, `langchain-google-genai`, `pinecone`, `langsmith`, `psycopg`

## Project Structure

```text
├── alembic.ini
├── pyproject.toml
├── requirements.txt
├── docs/
│   └── assistant_architecture.md
├── frontend/                     # React + TypeScript + Vite UI
│   ├── index.html
│   ├── package.json
│   └── src/
│       ├── api/client.ts         # Typed REST & WebSocket base client
│       ├── types/api.ts
│       └── components/
│           ├── TrackExplorer.tsx # Live WebSocket shipment tracking & tag browser
│           ├── SellerPortal.tsx  # Seller auth, Google login, product & tag management
│           ├── PartnerPortal.tsx # Partner auth, Google login, profile & status updates
│           ├── AdminPortal.tsx   # Store manager console + live WebSocket refresh
│           └── GoogleSignInButton.tsx
└── app/
    ├── main.py                   # FastAPI app, OpenAPI metadata, CORS, middleware, lifespan
    ├── config.py                 # Pydantic Settings (App, DB, Redis, JWT, Mail, Admin, Google)
    ├── utils.py                  # JWT, salted itsdangerous tokens, Google ID token verification
    ├── core/
    │   ├── exceptions.py         # Centralized AppException hierarchy & FastAPI handlers
    │   ├── security.py           # OAuth2PasswordBearer schemes (Seller, Partner, Admin)
    │   └── ws.py                 # WebSocket ConnectionManager
    ├── database/
    │   ├── models.py             # Product, ProductEvent, Tag, ProductTag, Review, Seller, DeliveryPartner, Assistant tables
    │   ├── session.py            # AsyncEngine, AsyncSession, create_db_tables
    │   └── redis.py              # Redis JTI blacklist helpers (DB 0)
    ├── schema/
    │   ├── admin.py              # AdminDashboardRead
    │   ├── auth.py               # GoogleLoginRequest
    │   ├── products.py           # ProductCreate, ProductRead, ProductUpdate, TagRead
    │   ├── product_events.py     # ProductEventCreate, ProductEventRead
    │   ├── review.py             # ReviewCreate, ReviewRead
    │   ├── seller.py             # SellerCreate, SellerRead
    │   ├── delivery_partner.py   # DeliveryPartnerCreate, DeliveryPartnerRead, DeliveryPartnerUpdate
    │   └── assistant.py          # Assistant schemas
    ├── services/
    │   ├── base.py               # Generic BaseService & UserService (auth, email verify, reset, Google login)
    │   ├── admin.py              # AdminService (store overview, products, sellers, partners, reviews)
    │   ├── product.py            # ProductService (CRUD + tags)
    │   ├── product_event.py      # ProductEventService (timeline, email notifications, WS broadcast)
    │   ├── notification.py       # NotificationService (dispatches Celery email tasks)
    │   ├── review.py             # ReviewService
    │   ├── seller.py             # SellerService(UserService[Seller])
    │   └── delivery_partner.py   # DeliveryPartnerService(UserService[DeliveryPartner])
    ├── worker/
    │   └── tasks.py              # Celery app (Redis DB 9) & async_to_sync FastMail tasks
    ├── templates/                # Jinja2 HTML email, tracking, review, and password reset templates
    ├── api/
    │   ├── dependencies.py       # Service, token, and role dependencies
    │   ├── routers.py            # Aggregates product, seller, delivery_partner, admin, ws routers
    │   └── router/
    │       ├── product.py        # Product, timeline, tag, review & tracking endpoints
    │       ├── seller.py         # Seller auth, verification, password reset & Google login
    │       ├── delivery_partner.py # Delivery Partner auth, profile & Google login
    │       ├── admin.py          # Store Admin login, dashboard & listings
    │       └── ws.py             # WebSocket endpoints (/ws/products/{id}, /ws/admin)
    ├── migrations/               # Async Alembic environment & versions
    ├── tests/
    │   └── test_main.py          # End-to-end API tests with DB & Redis cleanup
    └── Customer_support_assistant/
```

## Setup

### 1. Python Environments

On Windows (`.venv-win`):

```powershell
$env:VIRTUAL_ENV = ".venv-win"
uv sync --active
.\.venv-win\Scripts\Activate.ps1
```

On WSL Ubuntu (for Redis & Celery worker):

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
```

Frontend `frontend/.env`:

```env
VITE_GOOGLE_CLIENT_ID=<google-oauth-web-client-id>
```

### 3. Database Migrations

```powershell
.\.venv-win\Scripts\alembic.exe upgrade head
.\.venv-win\Scripts\alembic.exe check
```

### 4. Frontend Dependencies

```powershell
cd frontend
npm install
```

## Running the Application

1. **Redis & Celery Worker (WSL Ubuntu):**
   ```bash
   source ~/.venvs/ecommerce/bin/activate
   sudo service redis-server start
   celery -A app.worker.tasks worker --loglevel=info
   ```
2. **FastAPI Backend (WSL or Windows):**
   ```bash
   fastapi dev app/main.py --host 0.0.0.0 --port 8000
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

## Testing & Type Checking

```powershell
.\.venv-win\Scripts\ty.exe check app/
cd frontend; npm run build
```

Run the full API test suite (in WSL, automatically cleans up all created DB & Redis test data):

```bash
~/.venvs/ecommerce/bin/pytest app/tests/test_main.py -v
```

## API Endpoints

### Products, Tags & Reviews
- `GET /track?id={uuid}` — Render HTML order tracking page (`track.html`)
- `GET /{id}` — Get a product by UUID (includes `timeline` and `tags`)
- `GET /products/{id}/timeline` — Get sorted `ProductEvent` timeline
- `POST /products` — Create a product, auto-assign a delivery partner, record `placed` event, and queue email *(Seller)*
- `PATCH /products?id={uuid}` — Update status/location/description, record `ProductEvent`, queue email, and broadcast WebSocket event *(Delivery Partner)*
- `DELETE /products/?id={uuid}` — Delete product and cascade events/reviews *(Seller)*
- `GET /products/tag?tag_name=...` — List all products with a tag
- `POST /products/tag?id={uuid}&tag_name=...` — Attach a tag to a product
- `DELETE /products/tag?id={uuid}&tag_name=...` — Detach a tag from a product
- `GET /review?token=...` & `POST /review?token=...` — Render and submit customer product review

### Seller (`/seller`)
- `POST /seller/signup`, `GET /seller/verify`, `POST /seller/login`, `POST /seller/google-login`, `GET /seller/dashboard`, `GET /seller/logout`, `GET /seller/forgot_password`, `GET /seller/reset_password_form`, `POST /seller/reset_password`

### Delivery Partner (`/partner`)
- `POST /partner/signup`, `GET /partner/verify`, `POST /partner/login`, `POST /partner/google-login`, `GET /partner/dashboard`, `PATCH /partner/profile`, `GET /partner/logout`, `GET /partner/forgot_password`, `GET /partner/reset_password_form`, `POST /partner/reset_password`

### Admin (`/admin`)
- `POST /admin/login`, `POST /admin/google-login`, `GET /admin/logout`, `GET /admin/dashboard`, `GET /admin/products`, `GET /admin/sellers`, `GET /admin/partners`, `GET /admin/reviews`

### WebSockets
- `WS /ws/products/{product_id}` — Live product status & timeline updates
- `WS /ws/admin?token={jwt}` — Live store-wide event stream for the Admin console
