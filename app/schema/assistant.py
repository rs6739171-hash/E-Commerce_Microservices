from datetime import datetime
from decimal import Decimal
from typing import Any
from uuid import UUID
from pydantic import BaseModel, ConfigDict


class OrderRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    customer: str | None = None
    customer_id: UUID | None = None
    product_id: UUID | None = None
    delivery_partner_id: UUID | None = None
    quantity: int = 1
    shipping_address: str | None = None
    destination_zip: int | None = None
    status: str | None = None
    amount: Decimal | None = None
    delivered: bool
    refunded: bool
    created_at: datetime | None = None


class RefundRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    thread_id: str
    order_id: str
    requested_by_customer_id: UUID | None = None
    decision: str
    reason: str | None = None
    manager_note: str | None = None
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


class AssistantChatRequest(BaseModel):
    message: str
    customer_id: str = "anonymous"
    thread_id: str | None = None


class AssistantChatResponse(BaseModel):
    thread_id: str
    answer: str
    refund_status: str = "none"
    refund_request_id: str | None = None
    waiting_message: str | None = None


class RefundDecisionRequest(BaseModel):
    approved: bool
    manager_note: str = ""
