from dataclasses import dataclass
from typing import Any, Literal
from uuid import UUID
from app.database.redis import is_jti_blacklisted
from app.config import admin_settings
from app.core.exceptions import InvalidToken
from app.core.security import (
    oauth2_scheme,
    oauth2_scheme_admin,
    oauth2_scheme_any,
    oauth2_scheme_customer,
    oauth2_scheme_partner,
)
from app.database.models import Customer, DeliveryPartner, Seller
from app.services.admin import AdminService
from app.services.customer import CustomerService
from app.services.delivery_partner import DeliveryPartnerService
from app.services.product_event import ProductEventService
from app.services.seller import SellerService
from app.database.session import get_session
from app.services.product import ProductService
from app.services.review import ReviewService
from app.utils import decode_access_token
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from fastapi import Depends
from typing_extensions import Annotated
SessionDep = Annotated[AsyncSession, Depends(get_session)]
def get_product_service(session: SessionDep):
    return ProductService(
        session,
        DeliveryPartnerService(session),
        ProductEventService(session),
    )

def get_product_event_service(session: SessionDep) -> ProductEventService:
    return ProductEventService(session)

def get_seller_service(session: SessionDep):
    return SellerService(session)

def get_delivery_partner_service(session: SessionDep) -> DeliveryPartnerService:
    return DeliveryPartnerService(session)

def get_review_service(session: SessionDep) -> ReviewService:
    return ReviewService(session)

def get_admin_service(session: SessionDep) -> AdminService:
    return AdminService(session)


def get_customer_service(session: SessionDep) -> CustomerService:
    return CustomerService(session)

async def get_access_token(token: Annotated[str, Depends(oauth2_scheme)]) -> dict[str, Any]:
    data = decode_access_token(token)
    if data is None or await is_jti_blacklisted(data["jti"]):
        raise InvalidToken("Invalid access token")
    return data
#Get logged in seller
async def get_current_seller(
    token_data: Annotated[dict[str, Any], Depends(get_access_token)],
    session: SessionDep,
) -> Seller:
    user = token_data.get("user")
    if not isinstance(user, dict) or "id" not in user:
        raise InvalidToken("Invalid token payload")
    seller = await session.get(Seller,UUID (user["id"]))
    if seller is None:
        raise InvalidToken("Seller not found")
    return seller

SellerDep = Annotated[Seller,Depends(get_current_seller)]

ProductDep = Annotated[ProductService,Depends(get_product_service)]

SellerServiceDep = Annotated[SellerService,Depends(get_seller_service)]

CurrentSellerDep = Annotated[Seller, Depends(get_current_seller)]


async def get_partner_access_token(
    token: Annotated[str, Depends(oauth2_scheme_partner)],
) -> dict[str, Any]:
    data = decode_access_token(token)
    if data is None or await is_jti_blacklisted(data["jti"]):
        raise InvalidToken("Invalid access token")
    return data


async def get_current_partner(
    token_data: Annotated[dict[str, Any], Depends(get_partner_access_token)],
    session: SessionDep,
) -> DeliveryPartner:
    user = token_data.get("user")
    if not isinstance(user, dict) or "id" not in user:
        raise InvalidToken("Invalid token payload")
    partner = await session.get(DeliveryPartner, UUID(user["id"]))
    if partner is None:
        raise InvalidToken("Delivery partner not found")
    return partner


DeliveryPartnerDep = Annotated[DeliveryPartner, Depends(get_current_partner)]

DeliveryPartnerServiceDep = Annotated[
    DeliveryPartnerService, Depends(get_delivery_partner_service)
]

ProductEventDep = Annotated[ProductEventService, Depends(get_product_event_service)]

ReviewServiceDep = Annotated[ReviewService, Depends(get_review_service)]


async def get_admin_access_token(
    token: Annotated[str, Depends(oauth2_scheme_admin)],
) -> dict[str, Any]:
    data = decode_access_token(token)
    if data is None or await is_jti_blacklisted(data["jti"]):
        raise InvalidToken("Invalid access token")
    user = data.get("user")
    if (
        not isinstance(user, dict)
        or user.get("role") != "admin"
        or user.get("email") != admin_settings.ADMIN_EMAIL
    ):
        raise InvalidToken("Admin authorization required")
    return data


AdminDep = Annotated[dict[str, Any], Depends(get_admin_access_token)]

AdminServiceDep = Annotated[AdminService, Depends(get_admin_service)]


async def get_customer_access_token(
    token: Annotated[str, Depends(oauth2_scheme_customer)],
) -> dict[str, Any]:
    data = decode_access_token(token)
    if data is None or await is_jti_blacklisted(data["jti"]):
        raise InvalidToken("Invalid access token")
    return data


async def get_current_customer(
    token_data: Annotated[dict[str, Any], Depends(get_customer_access_token)],
    session: SessionDep,
) -> Customer:
    user = token_data.get("user")
    if not isinstance(user, dict) or "id" not in user:
        raise InvalidToken("Invalid token payload")
    role = user.get("role")
    if role is not None and role != "customer":
        raise InvalidToken("Customer authorization required")
    customer = await session.get(Customer, UUID(user["id"]))
    if customer is None:
        raise InvalidToken("Customer not found")
    return customer


CustomerDep = Annotated[Customer, Depends(get_current_customer)]

CustomerServiceDep = Annotated[CustomerService, Depends(get_customer_service)]


@dataclass(frozen=True)
class AuthenticatedActor:
    id: str
    role: Literal["customer", "seller", "partner", "admin"]
    email: str
    name: str
    jti: str


async def get_authenticated_actor(
    token: Annotated[str | None, Depends(oauth2_scheme_any)],
    session: SessionDep,
) -> AuthenticatedActor:
    if not token:
        raise InvalidToken("Authentication required to use the support assistant")
    data = decode_access_token(token)
    if data is None or await is_jti_blacklisted(data["jti"]):
        raise InvalidToken("Invalid or expired access token")
    user = data.get("user")
    if not isinstance(user, dict):
        raise InvalidToken("Invalid token payload")

    role = user.get("role")
    if role == "admin" and user.get("email") == admin_settings.ADMIN_EMAIL:
        return AuthenticatedActor(
            id=f"admin:{admin_settings.ADMIN_EMAIL}",
            role="admin",
            email=admin_settings.ADMIN_EMAIL,
            name=admin_settings.ADMIN_NAME,
            jti=data["jti"],
        )

    raw_id = user.get("id")
    if not raw_id:
        raise InvalidToken("Invalid token payload")
    uid = UUID(str(raw_id))

    if role == "customer":
        customer = await session.get(Customer, uid)
        if customer is None:
            raise InvalidToken("Customer not found")
        return AuthenticatedActor(
            id=str(customer.id),
            role="customer",
            email=customer.email,
            name=customer.name,
            jti=data["jti"],
        )
    if role == "seller":
        seller = await session.get(Seller, uid)
        if seller is None:
            raise InvalidToken("Seller not found")
        return AuthenticatedActor(
            id=str(seller.id),
            role="seller",
            email=seller.email,
            name=seller.name,
            jti=data["jti"],
        )
    if role == "partner":
        partner = await session.get(DeliveryPartner, uid)
        if partner is None:
            raise InvalidToken("Delivery partner not found")
        return AuthenticatedActor(
            id=str(partner.id),
            role="partner",
            email=partner.email,
            name=partner.name,
            jti=data["jti"],
        )

    # Backward compatibility for legacy seller/partner tokens minted before role claim
    customer = await session.get(Customer, uid)
    if customer is not None:
        return AuthenticatedActor(
            id=str(customer.id),
            role="customer",
            email=customer.email,
            name=customer.name,
            jti=data["jti"],
        )
    seller = await session.get(Seller, uid)
    if seller is not None:
        return AuthenticatedActor(
            id=str(seller.id),
            role="seller",
            email=seller.email,
            name=seller.name,
            jti=data["jti"],
        )
    partner = await session.get(DeliveryPartner, uid)
    if partner is not None:
        return AuthenticatedActor(
            id=str(partner.id),
            role="partner",
            email=partner.email,
            name=partner.name,
            jti=data["jti"],
        )
    raise InvalidToken("Account not found")


ActorDep = Annotated[AuthenticatedActor, Depends(get_authenticated_actor)]