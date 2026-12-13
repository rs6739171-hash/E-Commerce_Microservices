from typing import Any
from uuid import UUID
from fastapi import HTTPException, status
from passlib.context import CryptContext
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import SQLModel, col, select

from app.database.models import User
from app.utils import generate_acess_token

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
    async def _add_user(self, credentials: BaseModel, password: str) -> UserT:
        user = self.model(
            **credentials.model_dump(exclude={"password"}),
            password_hash=pwd_context.hash(password),
        )
        return await self._add(user)

    async def login(self, email: str, password: str) -> str:
        result = await self.session.execute(
            select(self.model).where(col(self.model.email) == email)
        )
        user = result.scalar()
        if user is None or not pwd_context.verify(password, user.password_hash):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid email or password",
            )
        return generate_acess_token(
            {
                "user": {
                    "id": str(getattr(user, "id")),
                }
            }
        )
