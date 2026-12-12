from app.api.router import product, seller
from fastapi import APIRouter

router = APIRouter()

router.include_router(product.router)
router.include_router(seller.router)