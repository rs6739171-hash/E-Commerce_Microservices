from datetime import datetime, timezone
from enum import Enum
from sqlmodel import SQLModel, Field
class ProductCategory(str, Enum):
    ELECTRONICS = "electronics"
    CLOTHING = "clothing"
    BOOKS = "books"
    HOME_OFFICE = "home_office"
    HOME_KITCHEN = "home_kitchen"
    SPORTS_OUTDOORS = "sports_outdoors"
    BEAUTY_PERSONAL_CARE = "beauty_personal_care"
    TOYS_GAMES = "toys_games"
    GROCERY = "grocery"
    HEALTH_WELLNESS = "health_wellness"
    AUTOMOTIVE = "automotive"
    ACCESSORIES = "accessories"



class Product(SQLModel,table=True):
    __tablename__ = "products"
    id:int = Field(default=None,primary_key=True)
    name:str = Field(max_length=100)
    price:float = Field(gt=0)
    stock:int = Field(ge=0)
    category: ProductCategory | None = Field(default=None, description="Not necessary to provide the category")
    created_at : datetime = Field(default_factory=lambda:datetime.now(timezone.utc))