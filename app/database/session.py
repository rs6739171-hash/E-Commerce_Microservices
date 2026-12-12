from sqlalchemy.ext.asyncio import create_async_engine,AsyncSession,async_sessionmaker
from fastapi import Depends
from typing_extensions import Annotated
from sqlmodel import SQLModel
from sqlalchemy import create_engine
from app.config import settings

engine = create_async_engine(settings.DATABASE_URL,echo=True,connect_args={"check_same_thread":False})

async_session=async_sessionmaker(bind=engine,class_=AsyncSession,expire_on_commit=False)

async def create_db_tables():
    async with engine.begin() as connection:
        await connection.run_sync(SQLModel.metadata.create_all)

async def get_session():
    async with async_session() as session:
        yield session

SessionDep = Annotated[AsyncSession, Depends(get_session)]