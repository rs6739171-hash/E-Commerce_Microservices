from uuid import uuid4
import uuid
from pathlib import Path
from itsdangerous import BadSignature, SignatureExpired, URLSafeTimedSerializer
from app.config import google_auth_settings, securitySettings as st
from app.core.exceptions import BadRequestError, InvalidToken
from datetime import datetime, timedelta, timezone
from typing import Any
import httpx
import jwt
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
        raise InvalidToken("Expired Token")
    except jwt.PyJWTError:
        return None


async def verify_google_id_token(id_token: str) -> dict[str, str]:
    client_id = google_auth_settings.GOOGLE_CLIENT_ID.strip()
    if not client_id:
        raise BadRequestError(
            "Google login is not configured (missing GOOGLE_CLIENT_ID)"
        )
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": id_token},
        )
    if res.status_code != 200:
        raise InvalidToken("Invalid Google ID token")
    payload = res.json()
    if payload.get("aud") != client_id or payload.get("email_verified") not in (
        True,
        "true",
    ):
        raise InvalidToken("Invalid Google ID token")
    email = payload.get("email")
    if not isinstance(email, str) or not email:
        raise InvalidToken("Google account email not available")
    name = payload.get("name")
    return {
        "email": email,
        "name": name if isinstance(name, str) and name else email.split("@")[0],
    }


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


async def verify_google_id_token(id_token: str) -> dict[str, str]:
    client_id = google_auth_settings.GOOGLE_CLIENT_ID.strip()
    if not client_id:
        raise BadRequestError(
            "Google login is not configured (missing GOOGLE_CLIENT_ID)"
        )
    async with httpx.AsyncClient(timeout=10.0) as client:
        res = await client.get(
            "https://oauth2.googleapis.com/tokeninfo",
            params={"id_token": id_token},
        )
    if res.status_code != 200:
        raise InvalidToken("Invalid Google ID token")
    payload = res.json()
    if payload.get("aud") != client_id or payload.get("email_verified") not in (
        True,
        "true",
    ):
        raise InvalidToken("Invalid Google ID token")
    email = payload.get("email")
    if not isinstance(email, str) or not email:
        raise InvalidToken("Google account email not available")
    name = payload.get("name")
    return {
        "email": email,
        "name": name if isinstance(name, str) and name else email.split("@")[0],
    }