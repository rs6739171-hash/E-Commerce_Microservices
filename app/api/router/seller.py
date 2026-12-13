from app.database.redis import add_jti_to_blacklist
from redis.exceptions import RedisError
from app.database.models import Seller
from app.utils import decode_access_token
from fastapi import status
from app.core.security import oauth2_scheme
from typing_extensions import Annotated
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from app.api.dependencies import SellerServiceDep, get_access_token
from app.schema.seller import SellerCreate, SellerRead
from fastapi import APIRouter, Depends, HTTPException

router = APIRouter(prefix="/seller",tags=["Seller"])

@router.post("/signup")
async def register_seller(seller:SellerCreate,service:SellerServiceDep)->SellerRead:
    return SellerRead.model_validate(await service.add(seller), from_attributes=True)

@router.post("/login")
async def login(service:SellerServiceDep,request_form:OAuth2PasswordRequestForm=Depends()):
    token = await service.login(request_form.username,request_form.password)
    return {
        "access_token":token,
        "type":"jwt"}

@router.get("/dashboard")
async def get_dashbaord(token:Annotated[str,Depends(oauth2_scheme)],session:SellerServiceDep):
    data =  decode_access_token(token)
    
    if data is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail = "invalid access token"
        )
    seller = await session.get(data["user"]["id"])
    return seller

@router.get("/logout")
async def logout_seller(token_data : Annotated[dict,Depends(get_access_token)]):

    jti = token_data["jti"]
    await add_jti_to_blacklist(jti)
    return {"detail": "Successfully logged out"}