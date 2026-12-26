from uuid import uuid4
import uuid
from pathlib import Path
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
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

#define path variaables 
APP_DIR = Path(__file__).resolve().parent
TEMPLATES = APP_DIR/"templates"


def generate_acess_token(data:dict,expiry:timedelta=timedelta(days=1)):
    return jwt.encode(
            payload={
                **data,
                "jti":str(uuid4()),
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

    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code = 401,
            detail= "Expired Token"
        )
    except jwt.PyJWTError:
        return None


_serializer = URLSafeTimedSerializer(secret_key=st.JWT_SECRET)


def generate_url_safe_token(data: dict[str, Any], salt: str = "email-verify") -> str:
    return _serializer.dumps(data, salt=salt)


def decode_url_safe_token(
    token: str,
    expiry: timedelta = timedelta(days=1),
    salt: str = "email-verify",
) -> dict[str, Any] | None:
    try:
        return _serializer.loads(
            token,
            salt=salt,
            max_age=int(expiry.total_seconds()),
        )
    except (BadSignature, SignatureExpired):
        return None