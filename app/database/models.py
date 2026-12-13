from sqlalchemy.dialects import postgresql
from sqlalchemy import Column, ARRAY, INTEGER
from typing import List
from pydantic import EmailStr
from datetime import datetime, timezone
from enum import Enum
from sqlmodel import SQLModel, Field, Relationship
from uuid import UUID,uuid4

class ProductStatus(str, Enum):
    active = "active"
    low_stock = "low_stock"
    out_of_stock = "out_of_stock"
    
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
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    name:str = Field(max_length=100)
    price:float = Field(gt=0)
    stock:int = Field(ge=0)
    status : ProductStatus = Field(default=ProductStatus.active)
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),default_factory=datetime.now)
    seller_id:UUID = Field(foreign_key="seller.id")
    delivery_partner_id:UUID = Field(foreign_key="delivery_partner.id")
    seller: "Seller" = Relationship(back_populates="product",sa_relationship_kwargs={"lazy":"selectin"})
    delivery_partner: "DeliveryPartner" = Relationship(back_populates="product",sa_relationship_kwargs={"lazy":"selectin"})

class User(SQLModel):
    name:str
    email:EmailStr
    password_hash:str = Field(exclude=True)

class Seller(User,table=True):
    __tablename__ = "seller"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),default_factory=datetime.now)
    
    address : str
    product: List[Product] = Relationship(back_populates="seller",sa_relationship_kwargs={"lazy":"selectin"})

class DeliveryPartner(User,table=True):
    __tablename__= "delivery_partner"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),default_factory=datetime.now)
    serviceable_zipcode : List[int] = Field(sa_column=Column(ARRAY(INTEGER)))
    max_handling_capacity: int
    product: List[Product] = Relationship(back_populates="delivery_partner",sa_relationship_kwargs={"lazy":"selectin"})