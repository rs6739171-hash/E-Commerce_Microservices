from collections.abc import Awaitable, Callable
from contextlib import asynccontextmanager
import time

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware

from app.api import routers
from app.config import app_settings
from app.core.exceptions import add_exception_handlers
from app.Customer_support_assistant.main.services.guardrails import get_rails
from app.database.session import create_db_tables



@asynccontextmanager
async def lifespan(app:FastAPI):
    await create_db_tables()
    try:
        get_rails()
    except Exception:
        pass
    yield

openapi_tags = [
    {
        "name": "Products",
        "description": "Manage products, shipment tracking, timelines, tags, and customer reviews.",
    },
    {
        "name": "Seller",
        "description": "Seller registration, email verification, JWT authentication, and password reset.",
    },
    {
        "name": "Delivery Partner",
        "description": "Delivery partner onboarding, profile management, authentication, and password reset.",
    },
    {
        "name": "Admin",
        "description": "Store manager endpoints to view all products, sellers, delivery partners, reviews, and HITL refund approvals.",
    },
    {
        "name": "Assistant",
        "description": "AI Customer Support Assistant powered by Google ADK, NeMo Guardrails, Pinecone, and LangSmith.",
    },
    {
        "name": "WebSockets",
        "description": "Real-time WebSocket streams for product tracking and store admin updates.",
    },
]

app = FastAPI(
    title=app_settings.APP_NAME,
    summary="E-Commerce Microservices API for sellers, delivery partners, and order tracking.",
    description=(
        "REST API for managing products, shipment timelines, product tags, "
        "seller and delivery partner authentication, email notifications, and customer reviews."
    ),
    version="0.1.0",
    openapi_tags=openapi_tags,
    docs_url="/docs",
    redoc_url="/redoc",
    contact={"name": f"{app_settings.APP_NAME} API Support"},
    license_info={"name": "MIT"},
    lifespan=lifespan,
)
add_exception_handlers(app)
app.include_router(routers.router)

@app.middleware("http")
async def custom_middleware(
    request: Request,
    call_next: Callable[[Request], Awaitable[Response]],
) -> Response:
    start = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - start
    response.headers["X-Process-Time"] = f"{duration:.4f}s"
    return response


app.add_middleware(
    CORSMiddleware,
    allow_origins=app_settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)