from pathlib import Path
from pydantic import EmailStr
from app.config import _app_settings
from app.database.redis import add_jti_to_blacklist
from redis.exceptions import RedisError
from app.database.models import Seller
from app.utils import decode_access_token
from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from app.core.security import oauth2_scheme
from typing_extensions import Annotated
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from app.api.dependencies import SellerServiceDep, get_access_token
from app.schema.seller import SellerCreate, SellerRead

router = APIRouter(prefix="/seller",tags=["Seller"])
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parents[2] / "templates")
)

@router.post("/signup")
async def register_seller(seller:SellerCreate,service:SellerServiceDep)->SellerRead:
    return SellerRead.model_validate(await service.add(seller), from_attributes=True)


@router.get("/verify")
async def verify_seller_email(token: str, service: SellerServiceDep) -> dict[str, str]:
    await service.verify_email(token)
    return {"detail": "Email verified successfully"}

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


@router.get("/forgot_password")
async def forgot_password(
    email: EmailStr,
    service: SellerServiceDep,
) -> dict[str, str]:
    await service.send_password_reset_link(email)
    return {"detail": "If that email exists, a password reset link has been sent."}


@router.get("/reset_password_form", response_class=HTMLResponse)
async def reset_password_form(
    request: Request,
    token: str,
) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="reset_password.html",
        context={
            "app_name": _app_settings.APP_NAME,
            "action_url": f"/seller/reset_password?token={token}",
        },
    )


@router.post("/reset_password", response_class=HTMLResponse)
async def reset_password(
    request: Request,
    token: str,
    service: SellerServiceDep,
    password: str = Form(...),
) -> HTMLResponse:
    ok = await service.reset_password(token, password)
    return templates.TemplateResponse(
        request=request,
        name="reset_password_result.html",
        context={
            "success": ok,
            "app_name": _app_settings.APP_NAME,
        },
        status_code=status.HTTP_200_OK if ok else status.HTTP_400_BAD_REQUEST,
    )