from datetime import timedelta
from typing import Any
from uuid import UUID, uuid4
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import SQLModel, col, select

from app.config import _app_settings
from app.core.exceptions import (
    BadRequestError,
    ConflictError,
    EmailNotVerified,
    InvalidCredentials,
    UserNotFound,
)
from app.database.models import User
from app.services.notification import NotificationService
from app.utils import (
    decode_url_safe_token,
    generate_acess_token,
    generate_url_safe_token,
    verify_google_id_token,
)

pwd_context = CryptContext(schemes=["bcrypt"])


class BaseService[ModelT: SQLModel]:
    def __init__(self, model: type[ModelT], session: AsyncSession) -> None:
        self.model = model
        self.session = session

    async def get(self, id: UUID) -> ModelT | None:
        return await self.session.get(self.model, id)

    async def _add(self, entity: ModelT) -> ModelT:
        self.session.add(entity)
        await self.session.commit()
        await self.session.refresh(entity)
        return entity

    async def _update(self, entity: ModelT, data: dict[str, Any]) -> ModelT:
        entity.sqlmodel_update(data)
        return await self._add(entity)

    async def delete(self, id: UUID) -> bool:
        entity = await self.get(id)
        if entity is None:
            return False
        await self.session.delete(entity)
        await self.session.commit()
        return True


class UserService[UserT: User](BaseService[UserT]):
    def __init__(
        self,
        model: type[UserT],
        session: AsyncSession,
        verify_path: str = "/seller/verify",
        reset_path: str = "/seller/reset_password_form",
        role: str = "user",
    ) -> None:
        super().__init__(model, session)
        self.notification_service = NotificationService()
        self.verify_path = verify_path
        self.reset_path = reset_path
        self.role = role

    async def _add_user(self, credentials: BaseModel, password: str) -> UserT:
        data = credentials.model_dump(exclude={"password"})
        normalized_email = str(data.get("email", "")).strip().lower()
        data["email"] = normalized_email
        existing = await self.session.scalar(
            select(self.model).where(
                func.lower(col(self.model.email)) == normalized_email
            )
        )
        if existing is not None:
            raise ConflictError(
                f"An account with email {normalized_email} already exists"
            )
        user = self.model(
            **data,
            password_hash=pwd_context.hash(password),
        )
        saved_user = await self._add(user)
        user_id = str(getattr(saved_user, "id"))
        token = generate_url_safe_token({"id": user_id})
        verification_url = (
            f"http://{_app_settings.APP_DOMAIN}{self.verify_path}?token={token}"
        )
        await self.notification_service.send_email_with_template(
            recipients=[saved_user.email],
            subject=f"Verify your {_app_settings.APP_NAME} email address",
            context={
                "app_name": _app_settings.APP_NAME,
                "name": saved_user.name,
                "verification_url": verification_url,
            },
            template_name="mail_email_verify.html",
        )
        return saved_user

    async def verify_email(self, token: str) -> UserT:
        data = decode_url_safe_token(token, expiry=timedelta(hours=24))
        if data is None or "id" not in data:
            raise BadRequestError("Invalid or expired verification token")
        user = await self.get(UUID(data["id"]))
        if user is None:
            raise UserNotFound()
        user.email_verified = True
        return await self._add(user)

    async def send_password_reset_link(self, email: str) -> None:
        normalized_email = email.strip().lower()
        result = await self.session.execute(
            select(self.model).where(
                func.lower(col(self.model.email)) == normalized_email
            )
        )
        user = result.scalar()
        if user is None:
            return
        user_id = str(getattr(user, "id"))
        token = generate_url_safe_token({"id": user_id}, salt="password-reset")
        reset_url = (
            f"http://{_app_settings.APP_DOMAIN}{self.reset_path}?token={token}"
        )
        await self.notification_service.send_email_with_template(
            recipients=[user.email],
            subject=f"Reset your {_app_settings.APP_NAME} password",
            context={
                "app_name": _app_settings.APP_NAME,
                "name": user.name,
                "reset_url": reset_url,
            },
            template_name="mail_password_reset.html",
        )

    async def reset_password(self, token: str, new_password: str) -> bool:
        data = decode_url_safe_token(
            token, expiry=timedelta(minutes=30), salt="password-reset"
        )
        if data is None or "id" not in data:
            return False
        user = await self.get(UUID(data["id"]))
        if user is None:
            return False
        user.password_hash = pwd_context.hash(new_password)
        await self._add(user)
        return True

    async def login(self, email: str, password: str) -> str:
        normalized_email = email.strip().lower()
        result = await self.session.execute(
            select(self.model).where(
                func.lower(col(self.model.email)) == normalized_email
            )
        )
        user = result.scalar()
        if user is None or not pwd_context.verify(password, user.password_hash):
            raise InvalidCredentials()
        if not user.email_verified:
            raise EmailNotVerified()
        return generate_acess_token(
            {
                "user": {
                    "id": str(getattr(user, "id")),
                    "role": self.role,
                    "email": user.email,
                }
            }
        )

    async def login_with_google(self, id_token: str) -> str:
        info = await verify_google_id_token(id_token)
        normalized_email = info["email"].strip().lower()
        result = await self.session.execute(
            select(self.model).where(
                func.lower(col(self.model.email)) == normalized_email
            )
        )
        user = result.scalar()
        if user is None:
            extra: dict[str, Any] = {}
            if hasattr(self.model, "serviceable_zipcode"):
                extra["serviceable_zipcode"] = []
                extra["max_handling_capacity"] = 1
            user = self.model(
                name=info["name"],
                email=normalized_email,
                password_hash=pwd_context.hash(uuid4().hex),
                email_verified=True,
                **extra,
            )
            user = await self._add(user)
        elif not user.email_verified:
            user.email_verified = True
            user = await self._add(user)
        return generate_acess_token(
            {
                "user": {
                    "id": str(getattr(user, "id")),
                    "role": self.role,
                    "email": user.email,
                }
            }
        )
