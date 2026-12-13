from typing import Sequence
from uuid import UUID, uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.database.models import Product, ProductEvent, ProductStatus
from app.services.base import BaseService


class ProductEventService(BaseService[ProductEvent]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ProductEvent, session)

    async def add(
        self,
        product: Product,
        location: int | None = None,
        status: ProductStatus = ProductStatus.placed,
    ) -> ProductEvent:
        event_location = (
            location
            if location is not None
            else (
                product.seller.zip_code
                if product.seller is not None and product.seller.zip_code is not None
                else product.destination
            )
        )
        new_event = ProductEvent(
            id=uuid4(),
            product_id=product.id,
            location=event_location,
            status=status,
        )
        return await self._add(new_event)

    async def get_timeline(self, product_id: UUID) -> Sequence[ProductEvent]:
        result = await self.session.execute(
            select(ProductEvent)
            .where(col(ProductEvent.product_id) == product_id)
            .order_by(col(ProductEvent.created_at))
        )
        return result.scalars().all()

    async def get_latest_status(self, product_id: UUID) -> ProductStatus | None:
        timeline = await self.get_timeline(product_id)
        return timeline[-1].status if timeline else None
