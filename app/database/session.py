from app.services.product import ProductService
from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from fastapi import Depends
from typing_extensions import Annotated
from sqlmodel import SQLModel
from app.config import settings

engine = create_async_engine(settings.POSTGRES_URL, echo=True)

async_session=async_sessionmaker(bind=engine,class_=AsyncSession,expire_on_commit=False)

async def create_db_tables():
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)

async def get_session():
    async with async_session() as session:
        yield session

SessionDep = Annotated[AsyncSession, Depends(get_session)]
def get_product_service(session:SessionDep):
    return ProductService(session)

ServiceDep = Annotated[ProductService,Depends(get_product_service)]