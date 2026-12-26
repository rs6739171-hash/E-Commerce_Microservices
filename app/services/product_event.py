from typing import Sequence
from uuid import UUID, uuid4
from fastapi import BackgroundTasks
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.database.models import Product, ProductEvent, ProductStatus
from app.services.base import BaseService
from app.services.notification import NotificationService


class ProductEventService(BaseService[ProductEvent]):
    def __init__(
        self,
        session: AsyncSession,
        tasks: BackgroundTasks | None = None,
    ) -> None:
        super().__init__(ProductEvent, session)
        self.notification_service = NotificationService(tasks=tasks)

    def _get_latest_timeline(self, product: Product) -> ProductEvent | None:
        if not product.timeline:
            return None
        return max(product.timeline, key=lambda event: event.created_at)

    def _generate_description(self, status: ProductStatus, location: int) -> str:
        match status:
            case ProductStatus.placed:
                return "assigned delivery partner"
            case ProductStatus.delivered:
                return "successfully delivered"
            case _:
                return f"scanned at {location}"

    async def add(self,product: Product,location: int | None = None,status: ProductStatus | None = None,description: str | None = None,) -> ProductEvent:
        latest_event = self._get_latest_timeline(product)
        if latest_event is not None:
            if location is None:
                location = latest_event.location
            if status is None:
                status = latest_event.status
        resolved_location = location if location is not None else product.destination
        resolved_status = status if status is not None else ProductStatus.placed
        resolved_description = (
            description
            if description is not None
            else self._generate_description(resolved_status, resolved_location)
        )
        new_event = ProductEvent(
            id=uuid4(),
            product_id=product.id,
            location=resolved_location,
            status=resolved_status,
            description=resolved_description,
        )
        saved_event = await self._add(new_event)
        await self.notification_service.send_product_event_email(
            product=product,
            status=resolved_status,
            description=resolved_description,
        )
        return saved_event
