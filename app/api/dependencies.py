from uuid import UUID
from app.database.redis import is_jti_blacklisted
from typing import Any
from app.core.security import oauth2_scheme, oauth2_scheme_partner
from app.database.models import DeliveryPartner, Seller
from app.services.delivery_partner import DeliveryPartnerService
from app.services.product_event import ProductEventService
from app.services.seller import SellerService
from app.database.session import get_session
from app.services.product import ProductService
from app.services.review import ReviewService
from app.utils import decode_access_token
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from fastapi import BackgroundTasks, Depends, HTTPException, status
from typing_extensions import Annotated
SessionDep = Annotated[AsyncSession, Depends(get_session)]
def get_product_service(session: SessionDep, tasks: BackgroundTasks):
    return ProductService(
        session,
        DeliveryPartnerService(session),
        ProductEventService(session, tasks=tasks),
    )

def get_product_event_service(
    session: SessionDep, tasks: BackgroundTasks
) -> ProductEventService:
    return ProductEventService(session, tasks=tasks)

def get_seller_service(session: SessionDep, tasks: BackgroundTasks):
    return SellerService(session, tasks=tasks)

def get_delivery_partner_service(
    session: SessionDep, tasks: BackgroundTasks
) -> DeliveryPartnerService:
    return DeliveryPartnerService(session, tasks=tasks)

def get_review_service(session: SessionDep) -> ReviewService:
    return ReviewService(session)

async def get_access_token(token: Annotated[str, Depends(oauth2_scheme)]) -> dict[str, Any]:
    data = decode_access_token(token)
    if data is None or await is_jti_blacklisted(data["jti"]):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token",
        )
    return data
#Get logged in seller
async def get_current_seller(
    token_data: Annotated[dict[str, Any], Depends(get_access_token)],
    session: SessionDep,
) -> Seller:
    user = token_data.get("user")
    if not isinstance(user, dict) or "id" not in user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    seller = await session.get(Seller,UUID (user["id"]))
    if seller is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Seller not found",
        )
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
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid access token",
        )
    return data


async def get_current_partner(
    token_data: Annotated[dict[str, Any], Depends(get_partner_access_token)],
    session: SessionDep,
) -> DeliveryPartner:
    user = token_data.get("user")
    if not isinstance(user, dict) or "id" not in user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token payload",
        )
    partner = await session.get(DeliveryPartner, UUID(user["id"]))
    if partner is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Delivery partner not found",
        )
    return partner


DeliveryPartnerDep = Annotated[DeliveryPartner, Depends(get_current_partner)]

DeliveryPartnerServiceDep = Annotated[
    DeliveryPartnerService, Depends(get_delivery_partner_service)
]

ProductEventDep = Annotated[ProductEventService, Depends(get_product_event_service)]

ReviewServiceDep = Annotated[ReviewService, Depends(get_review_service)]