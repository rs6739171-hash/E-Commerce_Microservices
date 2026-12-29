from app.schema.seller import SellerRead
from datetime import datetime
from uuid import UUID
from enum import Enum
import random
from pydantic import BaseModel, ConfigDict, EmailStr, Field, computed_field, field_validator
from app.database.models import ProductCategory, ProductStatus, Seller, TagName
from app.schema.product_events import ProductEventRead

def randowm_warehouse()->int:
    return random.randint(1,5)

class BaseProduct(BaseModel):
    name : str = Field(description="Product Title",
    min_length=3,max_length=100, examples=["Wireless Mechanical Keyboard"])
    price : float = Field(description="Price in USD", gt=0,le=1000, examples=[129.99])
    stock : int = Field(description="Units available in Warehouse",gt=0, examples=[25])
    destination : int= Field(description = "Zip code of product Destination", examples=[11001])
    client_contact_email : EmailStr = Field(description="Client email for status notifications", examples=["buyer@example.com"])
    client_contact_phone : str | None = Field(default=None, description="Client phone number", examples=["+1-555-0100"])

    
class TagRead(BaseModel):
    name: TagName
    instructions: str


class ProductRead(BaseProduct):
   id:UUID
   seller:SellerRead
   status : ProductStatus
   estimated_delivery : datetime
   timeline: list[ProductEventRead] = []
   tags: list[TagRead] = []
   


class ProductCreate(BaseProduct):
    pass

from typing import Literal


class ProductIssueReport(BaseModel):
    issue_type: Literal["damaged", "failed_attempt", "return_to_origin"] = Field(
        description="Type of delivery exception reported by the assigned delivery partner"
    )
    location: int | None = Field(
        default=None, description="Zip code where the exception occurred", examples=[11003]
    )
    description: str = Field(
        min_length=3,
        max_length=500,
        description="Details of the delivery issue",
        examples=["Outer box arrived crushed at sorting hub"],
    )


class ProductUpdate(BaseModel):
    status: ProductStatus | None = Field(default=None, description="Updated shipment status", examples=[ProductStatus.in_transit])
    location: int | None = Field(default=None, description="Zip code where the event occurred", examples=[11003])
    description: str | None = Field(default=None, description="Event note", examples=["Arrived at regional sorting hub"])
    estimated_delivery: datetime | None = Field(default=None, description="Updated estimated delivery timestamp")