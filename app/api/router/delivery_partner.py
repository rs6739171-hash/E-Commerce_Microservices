from typing import Annotated, Any
from fastapi import APIRouter, Depends
from fastapi.security import OAuth2PasswordRequestForm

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


@router.post("/signup", response_model=DeliveryPartnerRead)
async def register_delivery_partner(
    partner: DeliveryPartnerCreate,
    service: DeliveryPartnerServiceDep,
) -> DeliveryPartnerRead:
    return DeliveryPartnerRead.model_validate(
        await service.add(partner), from_attributes=True
    )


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
