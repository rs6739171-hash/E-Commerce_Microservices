from uuid import UUID
from app.database.redis import is_jti_blacklisted
from typing import Any
from app.core.security import oauth2_scheme
from app.database.models import Seller
from app.services.seller import SellerService
from app.database.session import get_session
from app.services.product import ProductService
from app.utils import decode_access_token
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from fastapi import Depends, HTTPException, status
from typing_extensions import Annotated
SessionDep = Annotated[AsyncSession, Depends(get_session)]
def get_product_service(session:SessionDep):
    return ProductService(session)

def get_seller_service(session:SessionDep):
    return SellerService(session)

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