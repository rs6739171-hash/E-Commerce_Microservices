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
    min_length=3,max_length=100)
    price : float = Field(description="Price in USD", gt=0,le=1000)
    stock : int = Field(description="Units available in Warehouse",gt=0)
    destination : int= Field(description = "Zip code of product Destination")
    client_contact_email : EmailStr = Field(description="Client email for status notifications")
    client_contact_phone : str | None = Field(default=None, description="Client phone number")

    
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

class ProductUpdate(BaseModel):
    status: ProductStatus | None = Field(default=None)
    location: int | None = Field(default=None)
    description: str | None = Field(default=None)
    estimated_delivery: datetime | None = Field(default=None)