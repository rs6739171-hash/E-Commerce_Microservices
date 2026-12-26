from typing import Sequence
from fastapi import BackgroundTasks, HTTPException
from sqlalchemy import any_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.database.models import DeliveryPartner, Product, ProductStatus
from app.schema.delivery_partner import DeliveryPartnerCreate, DeliveryPartnerUpdate
from app.services.base import UserService


class DeliveryPartnerService(UserService[DeliveryPartner]):
    def __init__(
        self, session: AsyncSession, tasks: BackgroundTasks | None = None
    ) -> None:
        super().__init__(
            DeliveryPartner,
            session,
            tasks=tasks,
            verify_path="/partner/verify",
            reset_path="/partner/reset_password_form",
        )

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

    async def get_by_zipcode(self, zipcode: int) -> Sequence[DeliveryPartner]:
        result = await self.session.execute(
            select(DeliveryPartner).where(
                any_(col(DeliveryPartner.serviceable_zipcode)) == zipcode
            )
        )
        return result.scalars().all()

    async def assign_order(
        self, product: Product
    ) -> DeliveryPartner:
        eligible_partners = await self.get_by_zipcode(product.destination)
        for partner in eligible_partners:
            if partner.current_handling_capacity > 0:
                partner.product.append(product)

                return partner
        raise HTTPException(status_code=406, detail="No Delivery Partners found")
