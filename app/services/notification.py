from fastapi import BackgroundTasks
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import EmailStr, SecretStr

from app.config import notification_settings
from app.database.models import Product, ProductStatus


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
            )
        )

    async def send_email(self,recipients: list[EmailStr],subject: str, body: str, ) -> None:
        message = MessageSchema(
            recipients=recipients,
            subject=subject,
            body=body,
            subtype=MessageType.html,
        )
        if self.tasks is not None:
            self.tasks.add_task(self.fastmail.send_message, message)
        else:
            await self.fastmail.send_message(message)

    async def send_product_event_email(
        self,
        product: Product,
        status: ProductStatus,
        description: str,
    ) -> None:
        subject = f"Order Update ({product.name}): {status.value.replace('_', ' ').title()}"
        body = (
            f"<h3>Product Update</h3>"
            f"<p><strong>Product:</strong> {product.name} ({product.id})</p>"
            f"<p><strong>Status:</strong> {status.value}</p>"
            f"<p><strong>Details:</strong> {description}</p>"
            f"<p><strong>Estimated Delivery:</strong> {product.estimated_delivery.strftime('%Y-%m-%d %H:%M UTC')}</p>"
        )
        await self.send_email(
            recipients=[product.client_contact_email],
            subject=subject,
            body=body,
        )
