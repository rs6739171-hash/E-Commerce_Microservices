from datetime import timedelta, datetime, timezone
from typing import Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Product, Seller, ProductStatus
from app.schema.products import ProductCreate
from app.services.base import BaseService
from app.services.delivery_partner import DeliveryPartnerService


class ProductService(BaseService[Product]):
    def __init__(self, session: AsyncSession,partner_service : DeliveryPartnerService) -> None:
        super().__init__(Product, session)
        self.partner_service = partner_service

    async def get(self, id: UUID) -> Product | None:
        return await self.get(id)

    async def add(self, product_create: ProductCreate, seller: Seller) -> Product:
        new_product = Product(**product_create.model_dump(), seller_id=seller.id,
        status = ProductStatus.placed,
        estimated_delivery=datetime.now(timezone.utc))
        await self.partner_service.assign_order(new_product)
        return await self._add(new_product)

    async def update(self, id: UUID, product_update: dict[str, Any]) -> Product | None:
        product = await self.get(id)
        if product is None:
            return None
        return await self._update(product, product_update)

    async def delete(self, id: UUID) -> bool:
        return await self.delete(id)
