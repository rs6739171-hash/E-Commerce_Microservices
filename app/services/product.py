from fastapi import HTTPException
from datetime import timedelta, datetime, timezone
from typing import Any
from uuid import UUID
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Product, Seller, ProductStatus, DeliveryPartner
from app.schema.products import ProductCreate, ProductUpdate
from app.services.base import BaseService
from app.services.delivery_partner import DeliveryPartnerService
from app.services.product_event import ProductEventService


class ProductService(BaseService[Product]):
    def __init__(
        self,session: AsyncSession,partner_service: DeliveryPartnerService,
        event_service: ProductEventService | None = None,) -> None:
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
        partner = await self.partner_service.assign_order(new_product)
        created = await self._add(new_product)
        await self.event_service.add(
            created,
            location=seller.zip_code,
            status=ProductStatus.placed,
            description=f"assigned to {partner.name}"
        )
        await self.session.refresh(created)
        return created

    async def update(
        self,
        id: UUID,
        product_update: ProductUpdate,
        partner: DeliveryPartner,
    ) -> Product | None:
        product = await self.get(id)
        if product is None:
            return None
        if product.delivery_partner_id != partner.id:
            raise HTTPException(
                status_code=403,
                detail="You are not authorized to update this product",
            )
        update_data = product_update.model_dump(exclude_none=True)

        create_event = (
            product_update.status is not None
            or product_update.location is not None
            or product_update.description is not None
            or product_update.estimated_delivery is None
        )
        if product_update.estimated_delivery is not None:
            product.estimated_delivery = product_update.estimated_delivery
        for key in ("estimated_delivery", "status", "location", "description"):
            update_data.pop(key, None)

        if update_data:
            product = await self._update(product, update_data)
        else:
            product = await self._add(product)

        if create_event:
            await self.event_service.add(
                product,
                location=product_update.location,
                status=product_update.status,
                description=product_update.description,
            )
            await self.session.refresh(product)
        return product

    async def delete(self, id: UUID) -> bool:
        return await super().delete(id)
