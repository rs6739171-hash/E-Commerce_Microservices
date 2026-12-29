from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Seller
from app.schema.seller import SellerCreate
from app.services.base import UserService


class SellerService(UserService[Seller]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(
            Seller,
            session,
            verify_path="/seller/verify",
            reset_path="/seller/reset_password_form",
            role="seller",
        )

    async def add(self, credentials: SellerCreate) -> Seller:
        return await self._add_user(credentials, credentials.password)
