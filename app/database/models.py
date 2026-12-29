from sqlalchemy.ext.asyncio.session import AsyncSession
from decimal import Decimal
from sqlalchemy.dialects import postgresql
from sqlalchemy import Column, ARRAY, INTEGER, Index, Numeric, text
from typing import Any, List
from pydantic import EmailStr
from datetime import datetime, timezone, timedelta
from enum import Enum
from sqlmodel import SQLModel, Field, Relationship, col, select
from uuid import UUID,uuid4

class TagName(str, Enum):
    EXPRESS = "express"
    STANDARD = "standard"
    FRAGILE = "fragile"
    HEAVY = "heavy"
    INTERNATIONAL = "international"
    DOMESTIC = "domestic"
    TEMPERATURE_CONTROLLED = "temperature_controlled"
    GIFT = "gift"
    RETURN = "return"
    DOCUMENTS = "documents"

    async def tag(self, session: AsyncSession) -> "Tag | None":
        return await session.scalar(
            select(Tag).where(col(Tag.name) == self))

class ProductTag(SQLModel, table=True):
    __tablename__ = "product_tag"

    product_id: UUID = Field(foreign_key="products.id", primary_key=True)
    tag_id: UUID = Field(foreign_key="tag.id", primary_key=True)

class Tag(SQLModel,table=True):
    __tablename__ = "tag"
    id: UUID = Field(sa_column=Column(postgresql.UUID,default=uuid4,primary_key=True,))
    name:TagName
    instructions: str
    products:list["Product"]=Relationship(
    back_populates="tags",link_model=ProductTag,sa_relationship_kwargs={"lazy":"immediate"},
    )


class ProductStatus(str, Enum):
    placed = "placed"
    in_transit = "in_transit"
    out_for_delivery = "out_for_delivery"
    delivered = "delivered"
    returned = "returned"
    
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
    client_contact_email : EmailStr
    client_contact_phone : str | None = Field(default=None)
    estimated_delivery : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default_factory= lambda : datetime.now(timezone.utc) + timedelta(days=3))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default_factory=lambda: datetime.now(timezone.utc))
    seller_id:UUID = Field(foreign_key="seller.id")
    delivery_partner_id:UUID = Field(foreign_key="delivery_partner.id")
    seller: "Seller" = Relationship(back_populates="product",
    sa_relationship_kwargs={"lazy":"selectin"})
    delivery_partner: "DeliveryPartner" = Relationship(back_populates="product",
    sa_relationship_kwargs={"lazy":"selectin"})
    timeline: List["ProductEvent"] = Relationship(back_populates="product",
    sa_relationship_kwargs={"lazy":"selectin","cascade":"all, delete-orphan"})
    reviews : List["Review"] = Relationship(back_populates="product",
    sa_relationship_kwargs={"lazy":"selectin","cascade":"all, delete-orphan"})
    tags: list[Tag] = Relationship(
    back_populates="products",link_model=ProductTag,sa_relationship_kwargs={"lazy":"immediate"})
    

    @property
    def status(self) -> ProductStatus|None:
        return self.timeline[-1].status if self.timeline else None

class ProductEvent(SQLModel,table=True):
    __tablename__ = "product_event"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default_factory=lambda: datetime.now(timezone.utc))
    location : int # zipcode where event was recorded
    status :ProductStatus
    description : str | None = Field(default=None)
    product_id: UUID = Field(foreign_key="products.id")
    product : Product = Relationship(back_populates="timeline",sa_relationship_kwargs={"lazy":"selectin"})


class Review(SQLModel,table=True):
    __tablename__ = "review"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default_factory=lambda: datetime.now(timezone.utc))
    comments : str  | None = Field(default = None)
    rating : int = Field(ge=1,le=5)
    product_id : UUID = Field(foreign_key="products.id")
    product : Product = Relationship(
    back_populates="reviews",sa_relationship_kwargs={"lazy":"selectin"})


class User(SQLModel):
    name:str
    email:EmailStr = Field(index=True, unique=True)
    password_hash:str = Field(exclude=True)
    email_verified : bool = Field(default=False)

class Seller(User,table=True):
    __tablename__ = "seller"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    address : str | None = Field(default=None)
    zip_code : int | None = Field(default=None)
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default_factory=lambda: datetime.now(timezone.utc))
    product: List[Product] = Relationship(back_populates="seller",
    sa_relationship_kwargs={"lazy":"selectin"})


class Customer(User, table=True):
    __tablename__ = "customer"
    id: UUID = Field(
        sa_column=Column(postgresql.UUID, primary_key=True, default=uuid4)
    )
    address: str | None = Field(default=None)
    zip_code: int | None = Field(default=None)
    created_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )
    orders: List["Order"] = Relationship(
        back_populates="customer_account",
        sa_relationship_kwargs={"lazy": "selectin"},
    )

class DeliveryPartner(User,table=True):
    __tablename__= "delivery_partner"
    id:UUID = Field(sa_column=Column(
        postgresql.UUID,primary_key=True,default=uuid4
    ))
    created_at : datetime = Field(sa_type=postgresql.TIMESTAMP(timezone=True),
    default_factory=lambda: datetime.now(timezone.utc))
    serviceable_zipcode : List[int] = Field(sa_column=Column(ARRAY(INTEGER)))
    max_handling_capacity: int
    product: List[Product] = Relationship(back_populates="delivery_partner",
    sa_relationship_kwargs={"lazy":"selectin"})
    @property
    def active_products(self):
        return [
        product for product in self.product
        if product.status not in [ProductStatus.delivered, ProductStatus.returned]]
    
    @property
    def current_handling_capacity(self) -> int:
        return self.max_handling_capacity-len(self.active_products)


# --- AI Customer Support Assistant Models ---


class Order(SQLModel, table=True):
    __tablename__ = "orders"
    id: str = Field(primary_key=True)
    customer: str | None = Field(default=None)
    customer_id: UUID | None = Field(
        default=None, foreign_key="customer.id", index=True
    )
    product_id: UUID | None = Field(
        default=None, foreign_key="products.id", index=True
    )
    delivery_partner_id: UUID | None = Field(
        default=None, foreign_key="delivery_partner.id"
    )
    quantity: int = Field(default=1, ge=1)
    shipping_address: str | None = Field(default=None)
    destination_zip: int | None = Field(default=None)
    status: str | None = Field(default=None)
    amount: Decimal | None = Field(default=None, sa_type=Numeric(12, 2))
    delivered: bool = Field(default=False)
    refunded: bool = Field(default=False)
    created_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )
    customer_account: Customer | None = Relationship(
        back_populates="orders",
        sa_relationship_kwargs={"lazy": "selectin"},
    )
    refund_requests: List["RefundRequest"] = Relationship(
        back_populates="order",
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class RefundRequest(SQLModel, table=True):
    __tablename__ = "refund_requests"
    __table_args__ = (
        Index(
            "uq_refund_requests_order_pending",
            "order_id",
            unique=True,
            postgresql_where=text("decision = 'pending'"),
        ),
    )
    id: UUID = Field(sa_column=Column(postgresql.UUID, primary_key=True, default=uuid4))
    thread_id: str
    order_id: str = Field(foreign_key="orders.id")
    requested_by_customer_id: UUID | None = Field(
        default=None, foreign_key="customer.id", index=True
    )
    decision: str = Field(default="pending")
    reason: str | None = Field(default=None)
    manager_note: str | None = Field(default=None)
    amount: Decimal = Field(sa_type=Numeric(12, 2))
    created_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )
    decided_at: datetime | None = Field(
        default=None,
        sa_type=postgresql.TIMESTAMP(timezone=True),
    )
    order: Order = Relationship(
        back_populates="refund_requests",
        sa_relationship_kwargs={"lazy": "selectin"},
    )


class SupportEvent(SQLModel, table=True):
    __tablename__ = "events"
    id: UUID = Field(sa_column=Column(postgresql.UUID, primary_key=True, default=uuid4))
    thread_id: str | None = Field(default=None)
    kind: str | None = Field(default=None)
    detail: dict[str, Any] | None = Field(default=None, sa_type=postgresql.JSONB)
    created_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )


class SupportMessage(SQLModel, table=True):
    __tablename__ = "messages"
    id: UUID = Field(sa_column=Column(postgresql.UUID, primary_key=True, default=uuid4))
    thread_id: str | None = Field(default=None)
    role: str | None = Field(default=None)
    content: str | None = Field(default=None)
    created_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )


class MemoryFact(SQLModel, table=True):
    __tablename__ = "memory_facts"
    thread_id: str = Field(primary_key=True)
    key: str = Field(primary_key=True)
    value: str
    updated_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )


class CustomerMemory(SQLModel, table=True):
    __tablename__ = "customer_memories"
    id: UUID = Field(
        sa_column=Column(postgresql.UUID(as_uuid=True), primary_key=True, default=uuid4)
    )
    thread_id: UUID = Field(
        sa_column=Column(
            postgresql.UUID(as_uuid=True), nullable=False, index=True, default=uuid4
        )
    )
    customer_id: str = Field(index=True)
    key: str = Field(index=True)
    value: str
    created_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )
    updated_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )


class KnowledgeDocument(SQLModel, table=True):
    __tablename__ = "knowledge_documents"
    id: str = Field(primary_key=True)
    title: str | None = Field(default=None)
    body: str | None = Field(default=None)
    created_at: datetime = Field(
        sa_type=postgresql.TIMESTAMP(timezone=True),
        default_factory=lambda: datetime.now(timezone.utc),
    )