from app.api.router import admin, assistant, customer, delivery_partner, product, seller, ws
from fastapi import APIRouter

router = APIRouter()

router.include_router(product.router)
router.include_router(seller.router)
router.include_router(delivery_partner.router)
router.include_router(customer.router)
router.include_router(admin.router)
router.include_router(assistant.router)
router.include_router(ws.router)