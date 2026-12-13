from uuid import UUID
from fastapi import APIRouter, HTTPException, status

from app.api.dependencies import DeliveryPartnerDep, ProductDep, ProductEventDep
from app.schema.product_events import ProductEventCreate, ProductEventRead

router = APIRouter(prefix="/events", tags=["Product Events"])


@router.get("/{product_id}", response_model=list[ProductEventRead])
async def get_product_timeline(
    product_id: UUID,
    service: ProductEventDep,
) -> list[ProductEventRead]:
    events = await service.get_timeline(product_id)
    return [
        ProductEventRead.model_validate(event, from_attributes=True)
        for event in events
    ]


@router.post("/", response_model=ProductEventRead)
async def create_product_event(
    data: ProductEventCreate,
    service: ProductEventDep,
    product_service: ProductDep,
    _: DeliveryPartnerDep,
) -> ProductEventRead:
    product = await product_service.get(data.product_id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product with given ID not found",
        )
    event = await service.add(
        product=product,
        location=data.location,
        status=data.status,
        description=data.description,
    )
    return ProductEventRead.model_validate(event, from_attributes=True)
