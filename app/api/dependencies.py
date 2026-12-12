from app.database.session import get_session
from app.services.product import ProductService
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from fastapi import Depends
from typing_extensions import Annotated
SessionDep = Annotated[AsyncSession, Depends(get_session)]
def get_product_service(session:SessionDep):
    return ProductService(session)

ServiceDep = Annotated[ProductService,Depends(get_product_service)]