from datetime import datetime
from uuid import UUID
from pydantic import BaseModel, ConfigDict

from app.database.models import ProductStatus


class BaseProductEvent(BaseModel):
    location: int
    status: ProductStatus = ProductStatus.placed
    description: str | None = None


class ProductEventCreate(BaseProductEvent):
    product_id: UUID


class ProductEventRead(BaseProductEvent):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    product_id: UUID
    created_at: datetime
