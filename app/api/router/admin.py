from typing import Annotated, Any
from uuid import UUID
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

from app.Customer_support_assistant.main.agents.workflow import resolve_manager_decision
from app.api.dependencies import AdminDep, AdminServiceDep
from app.core.exceptions import EntityNotFound
from app.database.models import DeliveryPartner, Product, RefundRequest, Review, Seller
from app.database.redis import add_jti_to_blacklist
from app.schema.admin import AdminDashboardRead
from app.schema.assistant import RefundDecisionRequest, RefundRequestRead
from app.schema.auth import GoogleLoginRequest
from app.schema.delivery_partner import DeliveryPartnerRead
from app.schema.products import ProductRead
from app.schema.review import ReviewRead
from app.schema.seller import SellerRead

router = APIRouter(prefix="/admin", tags=["Admin"])


@router.post(
    "/login",
    summary="Admin login",
    description="Authenticate the store admin using configured credentials and return a JWT access token.",
    responses={401: {"description": "Invalid email or password"}},
)
async def login(
    service: AdminServiceDep,
    request_form: OAuth2PasswordRequestForm = Depends(),
) -> dict[str, str]:
    token = service.login(request_form.username, request_form.password)
    return {
        "access_token": token,
        "type": "jwt",
    }


@router.post(
    "/google-login",
    summary="Admin login with Google",
    description="Verify a Google Identity ID token matching ADMIN_EMAIL and return an admin JWT access token.",
    responses={400: {"description": "Google login not configured"}, 401: {"description": "Unauthorized Google account"}},
)
async def google_login(
    body: GoogleLoginRequest,
    service: AdminServiceDep,
) -> dict[str, str]:
    token = await service.login_with_google(body.credential)
    return {"access_token": token, "type": "jwt"}


@router.get(
    "/logout",
    summary="Admin logout",
    description="Blacklist the current admin JWT token in Redis.",
    responses={401: {"description": "Invalid access token"}},
)
async def logout_admin(token_data: AdminDep) -> dict[str, str]:
    await add_jti_to_blacklist(token_data["jti"])
    return {"detail": "Successfully logged out"}


@router.get(
    "/dashboard",
    response_model=AdminDashboardRead,
    summary="Admin dashboard",
    description="Get store-wide counts for products, sellers, delivery partners, and reviews.",
    responses={401: {"description": "Invalid access token"}},
)
async def get_dashboard(
    _admin: AdminDep,
    service: AdminServiceDep,
) -> AdminDashboardRead:
    return await service.get_dashboard()


@router.get(
    "/products",
    response_model=list[ProductRead],
    summary="List all products",
    description="View all products across all sellers and delivery partners.",
    responses={401: {"description": "Invalid access token"}},
)
async def get_all_products(
    _admin: AdminDep,
    service: AdminServiceDep,
) -> list[Product]:
    return await service.get_all_products()


@router.get(
    "/sellers",
    response_model=list[SellerRead],
    summary="List all sellers",
    description="Track all registered sellers in the store.",
    responses={401: {"description": "Invalid access token"}},
)
async def get_all_sellers(
    _admin: AdminDep,
    service: AdminServiceDep,
) -> list[Seller]:
    return await service.get_all_sellers()


@router.get(
    "/partners",
    response_model=list[DeliveryPartnerRead],
    summary="List all delivery partners",
    description="Track all registered delivery partners and their capacity/zip codes.",
    responses={401: {"description": "Invalid access token"}},
)
async def get_all_partners(
    _admin: AdminDep,
    service: AdminServiceDep,
) -> list[DeliveryPartner]:
    return await service.get_all_partners()


@router.get(
    "/reviews",
    response_model=list[ReviewRead],
    summary="List all reviews",
    description="View all customer product reviews.",
    responses={401: {"description": "Invalid access token"}},
)
async def get_all_reviews(
    _admin: AdminDep,
    service: AdminServiceDep,
) -> list[Review]:
    return await service.get_all_reviews()


@router.get(
    "/refund-requests",
    response_model=list[RefundRequestRead],
    summary="List HITL refund requests",
    description="View all pending and resolved refund requests awaiting Store Manager HITL decision.",
    responses={401: {"description": "Invalid access token"}},
)
async def get_all_refund_requests(
    _admin: AdminDep,
    service: AdminServiceDep,
) -> list[RefundRequest]:
    return await service.get_all_refund_requests()


@router.post(
    "/refund-requests/{refund_request_id}/decide",
    summary="Approve or reject a HITL refund request",
    description="Record Store Manager HITL decision for a pending refund request and mark the order refunded if approved.",
    responses={401: {"description": "Invalid access token"}, 404: {"description": "Refund request not found"}},
)
async def decide_refund_request(
    refund_request_id: UUID,
    body: RefundDecisionRequest,
    _admin: AdminDep,
) -> dict[str, Any]:
    res = await resolve_manager_decision(
        refund_request_id=refund_request_id,
        approved=body.approved,
        manager_note=body.manager_note,
    )
    if not res.get("found"):
        raise EntityNotFound("Refund request not found")
    return res
