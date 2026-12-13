from app.utils import generate_acess_token
from app.config import securitySettings as st
from datetime import datetime, timedelta, timezone
from typing import Any
from uuid import UUID
import jwt
from fastapi import HTTPException, status
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.database.models import Seller
from app.schema.seller import SellerCreate


pwd_context = CryptContext(schemes=["bcrypt"])

class SellerService:
    def __init__(self,session:AsyncSession):
        self.session = session

    async def get(self, id: UUID) -> Seller | None:
        return await self.session.get(Seller, id)
    async def add(self,credentials:SellerCreate)->Seller:
        seller = Seller(
            **credentials.model_dump(exclude={"password"}),
            password_hash= pwd_context.hash(credentials.password)
        )
        self.session.add(seller)
        await self.session.commit()
        await self.session.refresh(seller)
        return seller
    async def login(self, email: str, password: str) -> str:
        # validate credentials in the client request
        result = await self.session.execute(
            select(Seller).where(col(Seller.email) == email)
        )
        seller = result.scalar()
        if seller is None or not pwd_context.verify(password, seller.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        token = generate_acess_token(
            {
                "user":{
                    "id":str(seller.id)
                }
            }
        )
        return token