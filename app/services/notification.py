from collections.abc import Sequence
import logging
from typing import Any
from fastapi_mail import MessageSchema, MessageType
from pydantic import EmailStr

from app.config import _app_settings
from app.database.models import Product, ProductStatus
from app.utils import generate_url_safe_token
from app.worker.tasks import (
    _get_fastmail,
    send_email as send_email_task,
    send_email_with_template as send_email_with_template_task,
)

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self) -> None:
        pass

    async def send_email(
        self, recipients: Sequence[EmailStr | str], subject: str, body: str
    ) -> None:
        recipient_list = [str(recipient) for recipient in recipients]
        try:
            send_email_task.delay(
                recipients=recipient_list,
                subject=subject,
                body=body,
            )
        except Exception as exc:
            logger.warning("Celery send_email enqueue failed (%s); sending inline.", exc)
            message = MessageSchema(
                recipients=recipient_list,  # type: ignore[arg-type]
                subject=subject,
                body=body,
                subtype=MessageType.html,
            )
            await _get_fastmail().send_message(message)

    async def send_email_with_template(
        self,
        recipients: Sequence[EmailStr | str],
        subject: str,
        context: dict[str, Any],
        template_name: str,
    ) -> None:
        recipient_list = [str(recipient) for recipient in recipients]
        try:
            send_email_with_template_task.delay(
                recipients=recipient_list,
                subject=subject,
                context=context,
                template_name=template_name,
            )
        except Exception as exc:
            logger.warning(
                "Celery send_email_with_template enqueue failed (%s); sending inline.",
                exc,
            )
            message = MessageSchema(
                recipients=recipient_list,  # type: ignore[arg-type]
                subject=subject,
                template_body=context,
                subtype=MessageType.html,
            )
            await _get_fastmail().send_message(message, template_name=template_name)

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

    async def send_refund_decision_email(
        self,
        recipient_email: str,
        order_id: str,
        refund_request_id: str,
        amount: str,
        decision: str,
        manager_note: str = "",
    ) -> None:
        subject = f"{_app_settings.APP_NAME} Refund {decision.title()}: {order_id}"
        await self.send_email_with_template(
            recipients=[recipient_email],
            subject=subject,
            context={
                "app_name": _app_settings.APP_NAME,
                "order_id": order_id,
                "refund_request_id": refund_request_id,
                "amount": amount,
                "decision": decision,
                "manager_note": manager_note,
            },
            template_name="mail_refund_decision.html",
        )
