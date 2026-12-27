from pathlib import Path
from typing import Any

from asgiref.sync import async_to_sync
from celery import Celery
from fastapi_mail import ConnectionConfig, FastMail, MessageSchema, MessageType
from pydantic import SecretStr

from app.config import notification_settings, settings

TEMPLATE_DIR = Path(__file__).resolve().parent.parent / "templates"

celery = Celery(
    "api-task",
    broker=settings.REDIS_URL(9),
    backend=settings.REDIS_URL(9),
)


def _get_fastmail() -> FastMail:
    return FastMail(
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


@celery.task(name="send_email")
def send_email(recipients: list[str], subject: str, body: str) -> None:
    """Send an HTML email asynchronously via Celery."""
    message = MessageSchema(
        recipients=recipients,  # type: ignore[arg-type]
        subject=subject,
        body=body,
        subtype=MessageType.html,
    )
    async_to_sync(_get_fastmail().send_message)(message)


@celery.task(name="send_email_with_template")
def send_email_with_template(
    recipients: list[str],
    subject: str,
    context: dict[str, Any],
    template_name: str,
) -> None:
    """Send a Jinja2-templated HTML email asynchronously via Celery."""
    message = MessageSchema(
        recipients=recipients,  # type: ignore[arg-type]
        subject=subject,
        template_body=context,
        subtype=MessageType.html,
    )
    async_to_sync(_get_fastmail().send_message)(
        message, template_name=template_name
    )