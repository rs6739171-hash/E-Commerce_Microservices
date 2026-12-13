from fastapi.security import OAuth2PasswordRequestForm
from app.api.dependencies import SellerDep
from app.schema.seller import SellerCreate, SellerRead
from fastapi import APIRouter, Depends
router = APIRouter(prefix="/seller",tags=["Seller"])

@router.post("/signup")
async def register_seller(seller:SellerCreate,service:SellerDep)->SellerRead:
    return SellerRead.model_validate(await service.add(seller), from_attributes=True)

@router.post("/login")
async def login(service:SellerDep,request_form:OAuth2PasswordRequestForm=Depends()):
    token = await service.login(request_form.username,request_form.password)
    return {
        "access_token":token,
        "type":"jwt"
    }