from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr


class BaseDeliveryPartner(BaseModel):
    name: str
    email: EmailStr
    serviceable_zipcode: list[int]
    max_handling_capacity: int


class DeliveryPartnerCreate(BaseDeliveryPartner):
    password: str


class DeliveryPartnerRead(BaseDeliveryPartner):
    model_config = ConfigDict(from_attributes=True)

    id: UUID


class DeliveryPartnerUpdate(BaseModel):
    serviceable_zipcode: list[int] | None = None
    max_handling_capacity: int | None = None
