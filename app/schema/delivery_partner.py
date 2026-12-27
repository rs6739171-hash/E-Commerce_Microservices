from uuid import UUID
from pydantic import BaseModel, ConfigDict, EmailStr, Field


class BaseDeliveryPartner(BaseModel):
    name: str = Field(description="Delivery partner name", examples=["FastShip Logistics"])
    email: EmailStr = Field(description="Partner login email", examples=["partner@example.com"])
    serviceable_zipcode: list[int] = Field(description="List of serviceable zip codes", examples=[[11001, 11002, 11003]])
    max_handling_capacity: int = Field(description="Maximum concurrent shipments", gt=0, examples=[50])


class DeliveryPartnerCreate(BaseDeliveryPartner):
    password: str = Field(description="Account password", min_length=6, examples=["PartnerPass123!"])


class DeliveryPartnerRead(BaseDeliveryPartner):
    model_config = ConfigDict(from_attributes=True)

    id: UUID


class DeliveryPartnerUpdate(BaseModel):
    serviceable_zipcode: list[int] | None = Field(default=None, description="Updated list of serviceable zip codes", examples=[[11001, 11004]])
    max_handling_capacity: int | None = Field(default=None, description="Updated max capacity", gt=0, examples=[75])
