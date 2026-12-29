from decimal import Decimal
from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schema.assistant import OrderRead


class BaseCustomer(BaseModel):
    name: str = Field(description="Customer display name", examples=["Rishabh Shukla"])
    email: EmailStr = Field(
        description="Customer login and order email", examples=["buyer@example.com"]
    )
    zip_code: int | None = Field(
        default=None, description="Default delivery zip code", examples=[11001]
    )
    address: str | None = Field(
        default=None, description="Default shipping address", examples=["123 Market St"]
    )


class CustomerCreate(BaseCustomer):
    password: str = Field(
        description="Account password", min_length=6, examples=["StrongPass123!"]
    )


class CustomerRead(BaseCustomer):
    model_config = ConfigDict(from_attributes=True)

    id: UUID


class CheckoutItemRequest(BaseModel):
    product_id: UUID
    quantity: int = Field(ge=1, le=100)


class CheckoutRequest(BaseModel):
    items: list[CheckoutItemRequest] = Field(min_length=1)
    shipping_address: str = Field(min_length=3, max_length=300)
    zip_code: int = Field(gt=0)


class CheckoutResponse(BaseModel):
    orders: list[OrderRead]
    subtotal: Decimal
    shipping: Decimal
    total: Decimal
