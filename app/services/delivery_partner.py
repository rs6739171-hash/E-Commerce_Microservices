from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import DeliveryPartner
from app.schema.delivery_partner import DeliveryPartnerCreate, DeliveryPartnerUpdate
from app.services.base import UserService


class DeliveryPartnerService(UserService[DeliveryPartner]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(DeliveryPartner, session)

    async def add(self, credentials: DeliveryPartnerCreate) -> DeliveryPartner:
        return await self._add_user(credentials, credentials.password)

    async def update(
        self,
        partner: DeliveryPartner,
        partner_update: DeliveryPartnerUpdate,
    ) -> DeliveryPartner:
        return await self._update(
            partner, partner_update.model_dump(exclude_unset=True)
        )
