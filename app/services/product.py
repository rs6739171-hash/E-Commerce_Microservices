from datetime import timedelta, datetime, timezone
from typing import Any, Literal
from uuid import UUID, uuid4
from sqlalchemy.ext.asyncio import AsyncSession
from sqlmodel import col, select

from app.core.exceptions import ClientNotAuthorized, ProductNotFound

from app.database.models import Product, ProductTag, Seller, ProductStatus, DeliveryPartner, Tag, TagName
from app.schema.products import ProductCreate, ProductIssueReport, ProductUpdate
from app.services.base import BaseService
from app.services.delivery_partner import DeliveryPartnerService
from app.services.product_event import ProductEventService


class ProductService(BaseService[Product]):
    def __init__(
        self,session: AsyncSession,partner_service: DeliveryPartnerService,
        event_service: ProductEventService | None = None,) -> None:
        super().__init__(Product, session)
        self.partner_service = partner_service
        self.event_service = event_service or ProductEventService(session)

    async def get(self, id: UUID) -> Product | None:
        return await super().get(id)

    async def list_products(
        self,
        search: str | None = None,
        tag: TagName | None = None,
        min_price: float | None = None,
        max_price: float | None = None,
        in_stock: bool = False,
        sort: Literal["newest", "price_asc", "price_desc"] = "newest",
        limit: int = 50,
        offset: int = 0,
    ) -> list[Product]:
        stmt = select(Product)
        if tag is not None:
            stmt = (
                stmt.join(ProductTag, col(ProductTag.product_id) == col(Product.id))
                .join(Tag, col(Tag.id) == col(ProductTag.tag_id))
                .where(col(Tag.name) == tag)
            )
        if search:
            stmt = stmt.where(col(Product.name).ilike(f"%{search.strip()}%"))
        if min_price is not None:
            stmt = stmt.where(col(Product.price) >= min_price)
        if max_price is not None:
            stmt = stmt.where(col(Product.price) <= max_price)
        if in_stock:
            stmt = stmt.where(col(Product.stock) > 0)

        if sort == "price_asc":
            stmt = stmt.order_by(col(Product.price).asc())
        elif sort == "price_desc":
            stmt = stmt.order_by(col(Product.price).desc())
        else:
            stmt = stmt.order_by(col(Product.created_at).desc())

        stmt = stmt.offset(offset).limit(limit)
        result = await self.session.execute(stmt)
        return list(result.unique().scalars().all())

    async def report_issue(
        self,
        id: UUID,
        report: ProductIssueReport,
        partner: DeliveryPartner,
    ) -> Product | None:
        product = await self.get(id)
        if product is None:
            return None
        if product.delivery_partner_id != partner.id:
            raise ClientNotAuthorized(
                "You are not authorized to report an issue for this product"
            )
        issue_status = (
            ProductStatus.returned
            if report.issue_type == "return_to_origin"
            else (product.status or ProductStatus.in_transit)
        )
        await self.event_service.add(
            product,
            location=report.location,
            status=issue_status,
            description=f"[ISSUE: {report.issue_type}] {report.description}",
        )
        await self.session.refresh(product)
        return product

    async def add(self, product_create: ProductCreate, seller: Seller) -> Product:
        new_product = Product(
            **product_create.model_dump(),
            seller_id=seller.id,
            estimated_delivery=datetime.now(timezone.utc) + timedelta(days=3),
        )
        partner = await self.partner_service.assign_order(new_product)
        created = await self._add(new_product)
        await self.event_service.add(
            created,
            location=seller.zip_code,
            status=ProductStatus.placed,
            description=f"assigned to {partner.name}"
        )
        await self.session.refresh(created)
        return created

    async def update(
        self,
        id: UUID,
        product_update: ProductUpdate,
        partner: DeliveryPartner,
    ) -> Product | None:
        product = await self.get(id)
        if product is None:
            return None
        if product.delivery_partner_id != partner.id:
            raise ClientNotAuthorized("You are not authorized to update this product")
        update_data = product_update.model_dump(exclude_none=True)

        create_event = (
            product_update.status is not None
            or product_update.location is not None
            or product_update.description is not None
            or product_update.estimated_delivery is None
        )
        if product_update.estimated_delivery is not None:
            product.estimated_delivery = product_update.estimated_delivery
        for key in ("estimated_delivery", "status", "location", "description"):
            update_data.pop(key, None)

        if update_data:
            product = await self._update(product, update_data)
        else:
            product = await self._add(product)

        if create_event:
            await self.event_service.add(
                product,
                location=product_update.location,
                status=product_update.status,
                description=product_update.description,
            )
            await self.session.refresh(product)
        return product

    async def delete(self, id: UUID) -> bool:
        return await super().delete(id)

    # add tag to an existing product. if the tag does not exist , create it first. 
    async def add_tag(self, product_id: UUID, tag_name: TagName) -> Product:
        product = await self.get(product_id)
        if product is None:
            raise ProductNotFound()
        if any(tag.name == tag_name for tag in product.tags):
            return product
        tag = await tag_name.tag(self.session)
        if tag is None:
            tag = Tag(id=uuid4(), name=tag_name, instructions="")
            self.session.add(tag)
            await self.session.flush()
        product.tags.append(tag)
        return await self._add(product)

    # method to remove the tag
    async def remove_tag(self, product_id: UUID, tag_name: TagName) -> Product:
        product = await self.get(product_id)
        if product is None:
            raise ProductNotFound()
        tag = next((t for t in product.tags if t.name == tag_name), None)
        if tag is None:
            return product
        product.tags.remove(tag)
        return await self._add(product)

    async def get_by_tag(self, tag_name: TagName) -> list[Product]:
        tag = await tag_name.tag(self.session)
        if tag is None:
            return []
        return list(tag.products)
        