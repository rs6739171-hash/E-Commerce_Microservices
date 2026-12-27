from typing import Any
from fastapi import BackgroundTasks
from pydantic import EmailStr

from app.config import _app_settings
from app.database.models import Product, ProductStatus
from app.utils import generate_url_safe_token
from app.worker.tasks import (
    send_email as send_email_task,
    send_email_with_template as send_email_with_template_task,
)


class NotificationService:
    def __init__(self, tasks: BackgroundTasks | None = None) -> None:
        self.tasks = tasks

    async def send_email(self, recipients: list[EmailStr], subject: str, body: str) -> None:
        send_email_task.delay(
            recipients=[str(recipient) for recipient in recipients],
            subject=subject,
            body=body,
        )

    async def send_email_with_template(
        self,
        recipients: list[EmailStr],
        subject: str,
        context: dict[str, Any],
        template_name: str,
    ) -> None:
        send_email_with_template_task.delay(
            recipients=[str(recipient) for recipient in recipients],
            subject=subject,
            context=context,
            template_name=template_name,
        )

    async def send_product_event_email(
        self,
        product: Product,
        status: ProductStatus,
        description: str,
    ) -> None:
        subject = f"Order Update ({product.name}): {status.value.replace('_', ' ').title()}"
        context: dict[str, Any] = {
            "product_name": product.name,
            "product_id": str(product.id),
            "seller_name": product.seller.name if product.seller else "Seller",
            "partner_name": (
                product.delivery_partner.name
                if product.delivery_partner
                else "Delivery Partner"
            ),
            "location": (
                product.timeline[-1].location
                if product.timeline
                else product.destination
            ),
            "estimated_delivery": product.estimated_delivery.strftime(
                "%Y-%m-%d %H:%M UTC"
            ),
            "description": description,
            "status": status.value,
        }
        if status == ProductStatus.delivered:
            review_token = generate_url_safe_token(
                {"id": str(product.id)}, salt="product-review"
            )
            context["review_url"] = (
                f"http://{_app_settings.APP_DOMAIN}/review?token={review_token}"
            )
        await self.send_email_with_template(
            recipients=[product.client_contact_email],
            subject=subject,
            context=context,
            template_name=f"mail_{status.value}.html",
        )
