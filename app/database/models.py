from sqlalchemy.dialects import postgresql
from sqlalchemy import Column, ARRAY, INTEGER
from typing import List
from pydantic import EmailStr
from datetime import datetime, timezone, timedelta
from enum import Enum
from sqlmodel import SQLModel, Field, Relationship
from uuid import UUID,uuid4

class ProductStatus(str, Enum):
    placed = "placed"
    in_transit = "in_transit"
    out_for_delivery = "out_for_delivery"
    delivered = "delivered"
    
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
    destination : int
    estimated_delivery : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default_factory= lambda : datetime.now(timezone.utc) + timedelta(days=3))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default= lambda : datetime.now(timezone.utc))
    seller_id:UUID = Field(foreign_key="seller.id")
    delivery_partner_id:UUID = Field(foreign_key="delivery_partner.id")
    seller: "Seller" = Relationship(back_populates="product",
    sa_relationship_kwargs={"lazy":"selectin"})
    delivery_partner: "DeliveryPartner" = Relationship(back_populates="product",
    sa_relationship_kwargs={"lazy":"selectin"})
    timeline: List["ProductEvent"] = Relationship(back_populates="product",
    sa_relationship_kwargs={"lazy":"selectin"})

    @property
    def status(self) -> ProductStatus:
        return self.timeline[-1].status if self.timeline else ProductStatus.placed

class ProductEvent(SQLModel,table=True):
    __tablename__ = "product_event"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default= lambda : datetime.now(timezone.utc))
    location : int # zipcode where event was recorded
    status :ProductStatus
    description : str | None = Field(default=None)
    product_id: UUID = Field(foreign_key="products.id")
    product : Product = Relationship(back_populates="timeline",sa_relationship_kwargs={"lazy":"selectin"})


class User(SQLModel):
    name:str
    email:EmailStr
    password_hash:str = Field(exclude=True)

class Seller(User,table=True):
    __tablename__ = "seller"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    address : str | None = Field(default=None)
    zip_code : int | None = Field(default=None)
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default= lambda : datetime.now(timezone.utc))
    
    address : str
    product: List[Product] = Relationship(back_populates="seller",
    sa_relationship_kwargs={"lazy":"selectin"})

class DeliveryPartner(User,table=True):
    __tablename__= "delivery_partner"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default= lambda : datetime.now(timezone.utc))
    serviceable_zipcode : List[int] = Field(sa_column=Column(ARRAY(INTEGER)))
    max_handling_capacity: int
    product: List[Product] = Relationship(back_populates="delivery_partner",
    sa_relationship_kwargs={"lazy":"selectin"})
    @property
    def active_products(self) -> list[Product]:
        return [
            product
            for product in self.product
            if product.status != ProductStatus.delivered
        ]
    @property
    def current_handling_capacity(self) -> int:
        return self.max_handling_capacity-len(self.active_products)
    