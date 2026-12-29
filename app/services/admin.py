import hmac
from sqlalchemy import func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.config import admin_settings
from app.core.exceptions import InvalidCredentials
from app.database.models import DeliveryPartner, Product, RefundRequest, Review, Seller
from app.schema.admin import AdminDashboardRead
from app.utils import generate_acess_token, verify_google_id_token


class AdminService:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def login(self, email: str, password: str) -> str:
        configured_email = admin_settings.ADMIN_EMAIL.strip().lower()
        configured_password = admin_settings.ADMIN_PASSWORD
        if not configured_email or not configured_password:
            raise InvalidCredentials("Admin credentials are not configured")
        if not (
            hmac.compare_digest(email.strip().lower(), configured_email)
            and hmac.compare_digest(password, configured_password)
        ):
            raise InvalidCredentials()
        return generate_acess_token(
            {
                "user": {
                    "role": "admin",
                    "email": admin_settings.ADMIN_EMAIL,
                }
            }
        )

    async def login_with_google(self, id_token: str) -> str:
        configured_email = admin_settings.ADMIN_EMAIL.strip().lower()
        if not configured_email:
            raise InvalidCredentials("Admin credentials are not configured")
        info = await verify_google_id_token(id_token)
        if not hmac.compare_digest(info["email"].strip().lower(), configured_email):
            raise InvalidCredentials("Google account is not authorized as admin")
        return generate_acess_token(
            {
                "user": {
                    "role": "admin",
                    "email": admin_settings.ADMIN_EMAIL,
                }
            }
        )

    async def get_dashboard(self) -> AdminDashboardRead:
        total_products = await self.session.scalar(select(func.count()).select_from(Product)) or 0
        total_sellers = await self.session.scalar(select(func.count()).select_from(Seller)) or 0
        total_partners = (
            await self.session.scalar(select(func.count()).select_from(DeliveryPartner)) or 0
        )
        total_reviews = await self.session.scalar(select(func.count()).select_from(Review)) or 0
        pending_refunds = (
            await self.session.scalar(
                select(func.count())
                .select_from(RefundRequest)
                .where(col(RefundRequest.decision) == "pending")
            )
            or 0
        )
        return AdminDashboardRead(
            admin_name=admin_settings.ADMIN_NAME,
            admin_email=admin_settings.ADMIN_EMAIL,
            total_products=total_products,
            total_sellers=total_sellers,
            total_delivery_partners=total_partners,
            total_reviews=total_reviews,
            pending_refund_requests=pending_refunds,
        )

    async def get_all_products(self) -> list[Product]:
        result = await self.session.execute(
            select(Product).order_by(col(Product.created_at).desc())
        )
        return list(result.scalars().all())

    async def get_all_sellers(self) -> list[Seller]:
        result = await self.session.execute(
            select(Seller).order_by(col(Seller.created_at).desc())
        )
        return list(result.scalars().all())

    async def get_all_partners(self) -> list[DeliveryPartner]:
        result = await self.session.execute(
            select(DeliveryPartner).order_by(col(DeliveryPartner.created_at).desc())
        )
        return list(result.scalars().all())

    async def get_all_reviews(self) -> list[Review]:
        result = await self.session.execute(
            select(Review).order_by(col(Review.created_at).desc())
        )
        return list(result.scalars().all())

    async def get_all_refund_requests(self) -> list[RefundRequest]:
        result = await self.session.execute(
            select(RefundRequest).order_by(col(RefundRequest.created_at).desc())
        )
        return list(result.scalars().all())
