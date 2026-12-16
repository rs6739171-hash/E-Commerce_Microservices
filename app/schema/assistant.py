from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer: str | None = None
    status: str | None = None
    amount: Decimal | None = None
    delivered: bool
    refunded: bool


class RefundRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thread_id: str
    order_id: str
    decision: str
    amount: Decimal
    created_at: datetime
    decided_at: datetime | None = None


class SupportEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thread_id: str | None = None
    kind: str | None = None
    detail: dict[str, Any] | None = None
    created_at: datetime


class SupportMessageRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thread_id: str | None = None
    role: str | None = None
    content: str | None = None
    created_at: datetime


class MemoryFactRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    thread_id: str
    key: str
    value: str
    updated_at: datetime


class KnowledgeDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str | None = None
    body: str | None = None
    created_at: datetime
