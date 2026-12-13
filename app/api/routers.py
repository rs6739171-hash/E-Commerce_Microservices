from app.api.router import delivery_partner, product, product_event, seller
from fastapi import APIRouter

router = APIRouter()

router.include_router(product.router)
router.include_router(seller.router)
router.include_router(delivery_partner.router)
router.include_router(product_event.router)