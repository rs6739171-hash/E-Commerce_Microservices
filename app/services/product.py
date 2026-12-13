from datetime import timedelta, datetime, timezone
from typing import Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Product, Seller, ProductStatus
from app.schema.products import ProductCreate
from app.services.base import BaseService
from app.services.delivery_partner import DeliveryPartnerService
from app.services.product_event import ProductEventService


class ProductService(BaseService[Product]):
    def __init__(
        self,
        session: AsyncSession,
        partner_service: DeliveryPartnerService,
        event_service: ProductEventService | None = None,
    ) -> None:
        super().__init__(Product, session)
        self.partner_service = partner_service
        self.event_service = event_service or ProductEventService(session)

    async def get(self, id: UUID) -> Product | None:
        return await super().get(id)

    async def add(self, product_create: ProductCreate, seller: Seller) -> Product:
        new_product = Product(
            **product_create.model_dump(),
            seller_id=seller.id,
            estimated_delivery=datetime.now(timezone.utc) + timedelta(days=3),
        )
        await self.partner_service.assign_order(new_product)
        created = await self._add(new_product)
        await self.event_service.add(
            created,
            location=seller.zip_code,
            status=ProductStatus.placed,
        )
        await self.session.refresh(created)
        return created

    async def update(self, id: UUID, product_update: dict[str, Any]) -> Product | None:
        product = await self.get(id)
        if product is None:
            return None
        new_status = product_update.pop("status", None)
        location = product_update.pop("location", None)
        if product_update:
            product = await self._update(product, product_update)
        if new_status is not None:
            await self.event_service.add(
                product,
                location=location,
                status=ProductStatus(new_status),
            )
            await self.session.refresh(product)
        return product

    async def delete(self, id: UUID) -> bool:
        return await super().delete(id)
