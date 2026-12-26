from pathlib import Path
from typing import Any
from fastapi import BackgroundTasks
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import EmailStr, SecretStr

from app.config import _app_settings, notification_settings
from app.database.models import Product, ProductStatus
from app.utils import generate_url_safe_token

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"


class NotificationService:
    def __init__(self, tasks: BackgroundTasks | None = None) -> None:
        self.tasks = tasks
        self.fastmail = FastMail(
            ConnectionConfig(
                MAIL_USERNAME=notification_settings.MAIL_USERNAME,
                MAIL_PASSWORD=SecretStr(notification_settings.MAIL_PASSWORD),
                MAIL_FROM=notification_settings.MAIL_FROM,
                MAIL_PORT=notification_settings.MAIL_PORT,
                MAIL_SERVER=notification_settings.MAIL_SERVER,
                MAIL_FROM_NAME=notification_settings.MAIL_FROM_NAME,
                MAIL_STARTTLS=notification_settings.MAIL_STARTTLS,
                MAIL_SSL_TLS=notification_settings.MAIL_SSL_TLS,
                USE_CREDENTIALS=notification_settings.USE_CREDENTIALS,
                VALIDATE_CERTS=notification_settings.VALIDATE_CERTS,
                TEMPLATE_FOLDER=TEMPLATE_DIR,
            )
        )

    async def send_email(self,recipients: list[EmailStr],subject: str, body: str, ) -> None:
        message = MessageSchema(recipients=recipients,
            subject=subject,
            body=body,
            subtype=MessageType.html,
        )
        if self.tasks is not None:
            self.tasks.add_task(self.fastmail.send_message, message)
        else:
            await self.fastmail.send_message(message)

    async def send_email_with_template(
        self,
        recipients: list[EmailStr],
        subject: str,
        context: dict[str, Any],
        template_name: str,
    ) -> None:
        message = MessageSchema(
            recipients=recipients,
            subject=subject,
            template_body=context,
            subtype=MessageType.html,
        )
        if self.tasks is not None:
            self.tasks.add_task(
                self.fastmail.send_message, message, template_name=template_name
            )
        else:
            await self.fastmail.send_message(message, template_name=template_name)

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
