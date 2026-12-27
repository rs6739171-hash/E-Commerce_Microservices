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
from app.schema.auth import GoogleLoginRequest
from app.schema.delivery_partner import (
    DeliveryPartnerCreate,
    DeliveryPartnerRead,
    DeliveryPartnerUpdate,
)

router = APIRouter(prefix="/partner", tags=["Delivery Partner"])
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parents[2] / "templates")
)


@router.post(
    "/signup",
    response_model=DeliveryPartnerRead,
    summary="Register delivery partner",
    description="Create a delivery partner account and send an email verification link.",
)
async def register_delivery_partner(
    partner: DeliveryPartnerCreate,
    service: DeliveryPartnerServiceDep,
) -> DeliveryPartnerRead:
    return DeliveryPartnerRead.model_validate(
        await service.add(partner), from_attributes=True
    )


@router.get(
    "/verify",
    summary="Verify delivery partner email",
    description="Verify a delivery partner email address using the signed verification token.",
    responses={400: {"description": "Invalid or expired verification token"}, 404: {"description": "User not found"}},
)
async def verify_delivery_partner_email(
    token: str,
    service: DeliveryPartnerServiceDep,
) -> dict[str, str]:
    await service.verify_email(token)
    return {"detail": "Email verified successfully"}


@router.post(
    "/login",
    summary="Delivery partner login",
    description="Authenticate a verified delivery partner and return a JWT access token.",
    responses={401: {"description": "Invalid email or password"}, 403: {"description": "Email not verified"}},
)
async def login(
    service: DeliveryPartnerServiceDep,
    request_form: OAuth2PasswordRequestForm = Depends(),
) -> dict[str, str]:
    token = await service.login(request_form.username, request_form.password)
    return {
        "access_token": token,
        "type": "jwt",
    }


@router.post(
    "/google-login",
    summary="Delivery partner login with Google",
    description="Verify a Google Identity ID token and return a delivery partner JWT access token.",
    responses={400: {"description": "Google login not configured"}, 401: {"description": "Invalid Google ID token"}},
)
async def google_login(
    body: GoogleLoginRequest,
    service: DeliveryPartnerServiceDep,
) -> dict[str, str]:
    token = await service.login_with_google(body.credential)
    return {"access_token": token, "type": "jwt"}


@router.get(
    "/dashboard",
    response_model=DeliveryPartnerRead,
    summary="Delivery partner dashboard",
    description="Return the authenticated delivery partner profile.",
    responses={401: {"description": "Invalid access token"}},
)
async def get_dashboard(partner: DeliveryPartnerDep) -> DeliveryPartnerRead:
    return DeliveryPartnerRead.model_validate(partner, from_attributes=True)


@router.patch(
    "/profile",
    response_model=DeliveryPartnerRead,
    summary="Update delivery partner profile",
    description="Update serviceable zip codes or maximum handling capacity for the authenticated partner.",
    responses={401: {"description": "Invalid access token"}},
)
async def update_profile(
    body: DeliveryPartnerUpdate,
    partner: DeliveryPartnerDep,
    service: DeliveryPartnerServiceDep,
) -> DeliveryPartnerRead:
    updated = await service.update(partner, body)
    return DeliveryPartnerRead.model_validate(updated, from_attributes=True)


@router.get(
    "/logout",
    summary="Delivery partner logout",
    description="Blacklist the current delivery partner JWT token in Redis.",
    responses={401: {"description": "Invalid access token"}},
)
async def logout_partner(
    token_data: Annotated[dict[str, Any], Depends(get_partner_access_token)],
) -> dict[str, str]:
    jti = token_data["jti"]
    await add_jti_to_blacklist(jti)
    return {"detail": "Successfully logged out"}


@router.get(
    "/forgot_password",
    summary="Request delivery partner password reset",
    description="Send a password reset email if the delivery partner account exists.",
)
async def forgot_password(
    email: EmailStr,
    service: DeliveryPartnerServiceDep,
) -> dict[str, str]:
    await service.send_password_reset_link(email)
    return {"detail": "If that email exists, a password reset link has been sent."}


@router.get(
    "/reset_password_form",
    response_class=HTMLResponse,
    summary="Render delivery partner password reset form",
    description="Render the HTML form for resetting a delivery partner password.",
)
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


@router.post(
    "/reset_password",
    response_class=HTMLResponse,
    summary="Reset delivery partner password",
    description="Validate the reset token and update the delivery partner password.",
    responses={400: {"description": "Invalid or expired reset token"}},
)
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
