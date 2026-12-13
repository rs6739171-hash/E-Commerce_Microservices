from datetime import datetime
from uuid import UUID
from enum import Enum
import random
from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator
from app.database.models import ProductCategory, ProductStatus, Seller
from app.schema.product_events import ProductEventRead

def randowm_warehouse()->int:
    return random.randint(1,5)

class BaseProduct(BaseModel):
    name : str = Field(description="Product Title",
    min_length=3,max_length=100)
    price : float = Field(description="Price in USD", gt=0,le=1000)
    stock : int = Field(description="Units available in Warehouse",gt=0)
    destination : int= Field(description = "Zip code of product Destination")

    
class ProductRead(BaseProduct):
   id:UUID
   seller:Seller
   status : ProductStatus
   estimated_delivery : datetime
   timeline: list[ProductEventRead] = []


class ProductCreate(BaseProduct):
    pass

class ProductUpdate(BaseModel):
    name : str | None = Field(description="Product Title",default=None,
    min_length=3,max_length=100)
    price : float | None = Field(description="Price in USD", gt=0,le=1000,default=None)
    stock : int | None= Field(description="Units available in Warehouse",gt=0,default=None)
    warehouse : int | None = Field(
        description="Warehouse code : 1-5",default=None)
    category : ProductCategory | None = Field(default=None, description="Product category")
    status : ProductStatus | None = Field(default = None)
    estimated_delivery : datetime | None = Field(default = None)