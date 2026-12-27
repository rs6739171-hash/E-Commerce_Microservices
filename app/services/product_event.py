from uuid import uuid4
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.ws import ws_manager
from app.database.models import Product, ProductEvent, ProductStatus
from app.services.base import BaseService
from app.services.notification import NotificationService


class ProductEventService(BaseService[ProductEvent]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(ProductEvent, session)
        self.notification_service = NotificationService()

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
        await self.session.refresh(product)
        await self.notification_service.send_product_event_email(
            product=product,
            status=resolved_status,
            description=resolved_description,
        )
        event_payload = {
            "type": "product_event",
            "product_id": str(product.id),
            "status": resolved_status.value,
            "event": {
                "id": str(saved_event.id),
                "created_at": saved_event.created_at.isoformat(),
                "location": saved_event.location,
                "status": saved_event.status.value,
                "description": saved_event.description,
            },
        }
        await ws_manager.broadcast(f"product:{product.id}", event_payload)
        await ws_manager.broadcast("admin", event_payload)
        return saved_event
