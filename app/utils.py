from app.config import securitySettings as st
from datetime import datetime, timedelta, timezone
from typing import Any
import jwt
from fastapi import HTTPException, status
from passlib.context import CryptContext
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.database.models import Seller
from app.schema.seller import SellerCreate
import jwt

def generate_acess_token(data:dict,expiry:timedelta=timedelta(days=1)):
    return jwt.encode(
            payload={
                **data,
                "exp":datetime.now(timezone.utc)+expiry
            },
            algorithm=st.JWT_ALGORITHM,
            key=st.JWT_SECRET)

def decode_access_token(token:str)->dict | None:
    try:
        return jwt.decode(
                jwt=token,
                key=st.JWT_SECRET,
                algorithms=[st.JWT_ALGORITHM],
            )
    except jwt.PyJWTError:
        return None