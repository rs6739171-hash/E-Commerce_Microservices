from app.config import securitySettings as st
from datetime import datetime, timedelta, timezone
import secrets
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
    async def add(self,credentials:SellerCreate)->Seller:
        seller = Seller(
            **credentials.model_dump(exclude={"password"}),
            password= pwd_context.hash(credentials.password)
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
        if seller is None or not pwd_context.verify(password, seller.password):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        token = jwt.encode(
            payload={
                "user":{
                    "name":seller.name,
                    "email":seller.email
                },
                "exp":datetime.now(timezone.utc)+timedelta(days=1)
            },
            algorithm=st.JWT_ALGORITHM,
            key=st.JWT_SECRET
        )
        return token
        