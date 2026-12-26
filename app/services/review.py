from datetime import timedelta
from uuid import UUID, uuid4
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import Product, Review
from app.services.base import BaseService
from app.utils import decode_url_safe_token


class ReviewService(BaseService[Review]):
    def __init__(self, session: AsyncSession) -> None:
        super().__init__(Review, session)

    async def submit_review(
        self,
        token: str,
        rating: int,
        comments: str | None = None,
    ) -> Review:
        data = decode_url_safe_token(
            token, expiry=timedelta(days=7), salt="product-review"
        )
        if data is None or "id" not in data:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid or expired review token",
            )
        product = await self.session.get(Product, UUID(data["id"]))
        if product is None:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Product not found",
            )
        review = Review(
            id=uuid4(),
            product_id=product.id,
            rating=rating,
            comments=comments.strip() if comments else None,
        )
        return await self._add(review)
