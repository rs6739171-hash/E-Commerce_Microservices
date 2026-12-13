from typing import Sequence
from uuid import UUID, uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.database.models import Product, ProductEvent, ProductStatus
from app.services.base import BaseService


class ProductEventService(BaseService[ProductEvent]):
    def __init__(self, session: AsyncSession):
        super().__init__(ProductEvent, session)

    async def get_timeline(self, product_id: UUID) -> Sequence[ProductEvent]:
        result = await self.session.execute(
            select(ProductEvent)
            .where(col(ProductEvent.product_id) == product_id)
            .order_by(col(ProductEvent.created_at))
        )
        return result.scalars().all()

    async def get_latest_event(self, product_id: UUID) -> ProductEvent | None:
        timeline = await self.get_timeline(product_id)
        return timeline[-1] if timeline else None

    async def get_latest_status(self, product: Product) -> ProductStatus | None:
        if product is None:
            return None
        latest = await self.get_latest_event(product.id)
        return latest.status if latest else None

    def _generate_description(self, status: ProductStatus, location: int) -> str:
        match status:
            case ProductStatus.placed:
                return "assigned delivery partner"
            case ProductStatus.delivered:
                return "successfully delivered"
            case _:
                return f"scanned at {location}"

    async def add(
        self,
        product: Product,
        location: int | None = None,
        status: ProductStatus | None = None,
        description: str | None = None,
    ) -> ProductEvent:
        latest_event = await self.get_latest_event(product.id)
        if latest_event is not None:
            if location is None:
                location = latest_event.location
            if status is None:
                status = latest_event.status
        resolved_location = location if location is not None else product.destination
        resolved_status = status if status is not None else ProductStatus.placed
        new_event = ProductEvent(
            id=uuid4(),
            product_id=product.id,
            location=resolved_location,
            status=resolved_status,
            description=(
                description
                if description is not None
                else self._generate_description(resolved_status, resolved_location)
            ),
        )
        return await self._add(new_event)
