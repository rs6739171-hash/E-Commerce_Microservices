from app.services.seller import SellerService
from app.database.session import get_session
from app.services.product import ProductService
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from fastapi import Depends
from typing_extensions import Annotated
SessionDep = Annotated[AsyncSession, Depends(get_session)]
def get_product_service(session:SessionDep):
    return ProductService(session)

def get_seller_service(session:SessionDep):
    return SellerService(session)

ProductDep = Annotated[ProductService,Depends(get_product_service)]

SellerDep = Annotated[SellerService,Depends(get_seller_service)]