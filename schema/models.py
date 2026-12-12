from enum import Enum
import random
from pydantic import BaseModel, Field

def randowm_warehouse()->int:
    return random.randint(1,5)

class ProductStatus(str,Enum):
    active = "active"
    low_stock = "low_stock"
    out_of_stock = "out_of_stock"

class BaseProduct(BaseModel):
    name : str = Field(description="Product Title",
    min_length=3,max_length=100)
    price : float = Field(description="Price in USD", gt=0,le=1000)
    stock : int = Field(description="Units available in Warehouse",gt=0)
    warehouse : int = Field(
        description="Warehouse code : 1-5",default_factory=randowm_warehouse
    )
    
class ProductCreate(BaseProduct):
    pass

class ProductRead(BaseProduct):
    pass

class ProductUpdate(BaseModel):
    name : str | None = Field(description="Product Title",default=None,
    min_length=3,max_length=100)
    price : float | None = Field(description="Price in USD", gt=0,le=1000,default=None)
    stock : int | None= Field(description="Units available in Warehouse",gt=0,default=None)
    warehouse : int | None = Field(
        description="Warehouse code : 1-5",default=None)