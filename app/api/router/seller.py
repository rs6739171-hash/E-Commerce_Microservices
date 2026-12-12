from app.schema.seller import SellerCreate
from fastapi import APIRouter
router = APIRouter(prefix="/seller",tags=["Seller"])

@router("/signup")
async def register_seller(seller:SellerCreate):
    pass