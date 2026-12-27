from uuid import UUID
from app.database.redis import is_jti_blacklisted
from typing import Any
from app.config import admin_settings
from app.core.exceptions import InvalidToken
from app.core.security import oauth2_scheme, oauth2_scheme_admin, oauth2_scheme_partner
from app.database.models import DeliveryPartner, Seller
from app.services.admin import AdminService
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