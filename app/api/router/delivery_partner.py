from pathlib import Path
from typing import Annotated, Any
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr

from app.config import _app_settings
from app.api.dependencies import (
    DeliveryPartnerDep,
    DeliveryPartnerServiceDep,
    get_partner_access_token,
)
from app.database.redis import add_jti_to_blacklist
from app.schema.delivery_partner import (
    DeliveryPartnerCreate,
    DeliveryPartnerRead,
    DeliveryPartnerUpdate,
)

router = APIRouter(prefix="/partner", tags=["Delivery Partner"])
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parents[2] / "templates")
)


@router.post("/signup", response_model=DeliveryPartnerRead)
async def register_delivery_partner(
    partner: DeliveryPartnerCreate,
    service: DeliveryPartnerServiceDep,
) -> DeliveryPartnerRead:
    return DeliveryPartnerRead.model_validate(
        await service.add(partner), from_attributes=True
    )


@router.get("/verify")
async def verify_delivery_partner_email(
    token: str,
    service: DeliveryPartnerServiceDep,
) -> dict[str, str]:
    await service.verify_email(token)
    return {"detail": "Email verified successfully"}


@router.post("/login")
async def login(
    service: DeliveryPartnerServiceDep,
    request_form: OAuth2PasswordRequestForm = Depends(),
) -> dict[str, str]:
    token = await service.login(request_form.username, request_form.password)
    return {
        "access_token": token,
        "type": "jwt",
    }


@router.get("/dashboard", response_model=DeliveryPartnerRead)
async def get_dashboard(partner: DeliveryPartnerDep) -> DeliveryPartnerRead:
    return DeliveryPartnerRead.model_validate(partner, from_attributes=True)


@router.patch("/profile", response_model=DeliveryPartnerRead)
async def update_profile(
    body: DeliveryPartnerUpdate,
    partner: DeliveryPartnerDep,
    service: DeliveryPartnerServiceDep,
) -> DeliveryPartnerRead:
    updated = await service.update(partner, body)
    return DeliveryPartnerRead.model_validate(updated, from_attributes=True)


@router.get("/logout")
async def logout_partner(
    token_data: Annotated[dict[str, Any], Depends(get_partner_access_token)],
) -> dict[str, str]:
    jti = token_data["jti"]
    await add_jti_to_blacklist(jti)
    return {"detail": "Successfully logged out"}


@router.get("/forgot_password")
async def forgot_password(
    email: EmailStr,
    service: DeliveryPartnerServiceDep,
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
            "action_url": f"/partner/reset_password?token={token}",
        },
    )


@router.post("/reset_password", response_class=HTMLResponse)
async def reset_password(
    request: Request,
    token: str,
    service: DeliveryPartnerServiceDep,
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
