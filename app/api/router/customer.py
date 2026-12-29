from pathlib import Path
from typing import Annotated, Any
from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse
from fastapi.security import OAuth2PasswordRequestForm
from fastapi.templating import Jinja2Templates
from pydantic import EmailStr

from app.api.dependencies import (
    CustomerDep,
    CustomerServiceDep,
    get_customer_access_token,
)
from app.config import _app_settings
from app.database.models import Order
from app.database.redis import add_jti_to_blacklist
from app.schema.assistant import OrderRead
from app.schema.auth import GoogleLoginRequest
from app.schema.customer import (
    CheckoutRequest,
    CheckoutResponse,
    CustomerCreate,
    CustomerRead,
)

router = APIRouter(prefix="/customer", tags=["Customer"])
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parents[2] / "templates")
)


@router.post(
    "/signup",
    response_model=CustomerRead,
    summary="Register customer",
    description="Create a customer account and send an email verification link.",
    responses={409: {"description": "Email already registered"}},
)
async def register_customer(
    customer: CustomerCreate,
    service: CustomerServiceDep,
) -> CustomerRead:
    return CustomerRead.model_validate(
        await service.add(customer), from_attributes=True
    )


@router.get(
    "/verify",
    summary="Verify customer email",
    description="Verify a customer email address using the signed verification token.",
    responses={
        400: {"description": "Invalid or expired verification token"},
        404: {"description": "User not found"},
    },
)
async def verify_customer_email(
    token: str,
    service: CustomerServiceDep,
) -> dict[str, str]:
    await service.verify_email(token)
    return {"detail": "Email verified successfully"}


@router.post(
    "/login",
    summary="Customer login",
    description="Authenticate a verified customer and return a JWT access token.",
    responses={
        401: {"description": "Invalid email or password"},
        403: {"description": "Email not verified"},
    },
)
async def login(
    service: CustomerServiceDep,
    request_form: OAuth2PasswordRequestForm = Depends(),
) -> dict[str, str]:
    token = await service.login(request_form.username, request_form.password)
    return {"access_token": token, "type": "jwt"}


@router.post(
    "/google-login",
    summary="Customer login with Google",
    description="Verify a Google Identity ID token and return a customer JWT access token.",
    responses={
        400: {"description": "Google login not configured"},
        401: {"description": "Invalid Google ID token"},
    },
)
async def google_login(
    body: GoogleLoginRequest,
    service: CustomerServiceDep,
) -> dict[str, str]:
    token = await service.login_with_google(body.credential)
    return {"access_token": token, "type": "jwt"}


@router.get(
    "/dashboard",
    response_model=CustomerRead,
    summary="Customer profile",
    description="Return the authenticated customer profile.",
    responses={401: {"description": "Invalid access token"}},
)
async def get_dashboard(customer: CustomerDep) -> CustomerRead:
    return CustomerRead.model_validate(customer, from_attributes=True)


@router.get(
    "/orders",
    response_model=list[OrderRead],
    summary="List customer orders",
    description="Return orders belonging to the authenticated customer.",
    responses={401: {"description": "Invalid access token"}},
)
async def list_orders(
    customer: CustomerDep,
    service: CustomerServiceDep,
) -> list[Order]:
    return await service.get_orders(customer)


@router.post(
    "/checkout",
    response_model=CheckoutResponse,
    summary="Place order from cart",
    description="Atomically validate stock, decrement inventory, and create unified DB Order records for the authenticated customer.",
    responses={
        400: {"description": "Insufficient stock"},
        401: {"description": "Invalid access token"},
        404: {"description": "Product not found"},
    },
)
async def checkout(
    body: CheckoutRequest,
    customer: CustomerDep,
    service: CustomerServiceDep,
) -> CheckoutResponse:
    return await service.checkout(customer, body)


@router.get(
    "/logout",
    summary="Customer logout",
    description="Blacklist the current customer JWT token in Redis.",
    responses={401: {"description": "Invalid access token"}},
)
async def logout_customer(
    token_data: Annotated[dict[str, Any], Depends(get_customer_access_token)],
) -> dict[str, str]:
    await add_jti_to_blacklist(token_data["jti"])
    return {"detail": "Successfully logged out"}


@router.get(
    "/forgot_password",
    summary="Request customer password reset",
    description="Send a password reset email if the customer account exists.",
)
async def forgot_password(
    email: EmailStr,
    service: CustomerServiceDep,
) -> dict[str, str]:
    await service.send_password_reset_link(email)
    return {"detail": "If that email exists, a password reset link has been sent."}


@router.get(
    "/reset_password_form",
    response_class=HTMLResponse,
    summary="Render customer password reset form",
    description="Render the HTML form for resetting a customer password.",
)
async def reset_password_form(request: Request, token: str) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="reset_password.html",
        context={
            "app_name": _app_settings.APP_NAME,
            "action_url": "/customer/reset_password",
            "token": token,
        },
    )


@router.post(
    "/reset_password",
    response_class=HTMLResponse,
    summary="Reset customer password",
    description="Validate the reset token and update the customer password.",
)
async def reset_password(
    request: Request,
    service: CustomerServiceDep,
    token: str = Form(...),
    new_password: str = Form(..., min_length=6),
) -> HTMLResponse:
    ok = await service.reset_password(token, new_password)
    return templates.TemplateResponse(
        request=request,
        name="reset_password_result.html",
        context={
            "app_name": _app_settings.APP_NAME,
            "success": ok,
        },
        status_code=status.HTTP_200_OK if ok else status.HTTP_400_BAD_REQUEST,
    )
