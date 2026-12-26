from uuid import UUID
from app.api.dependencies import (
    DeliveryPartnerDep,
    ProductDep,
    SellerDep,
)
from fastapi import APIRouter, HTTPException, status

from app.database.models import Product
from app.schema.product_events import ProductEventRead
from app.schema.products import ProductCreate, ProductRead, ProductUpdate

router = APIRouter(tags=["Products"])


@router.get("/{id}", response_model=ProductRead)
async def get_products(id: UUID, service: ProductDep) -> Product:
    product = await service.get(id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.post("/products", response_model=ProductRead)
async def craete_product(
    data: ProductCreate,
    service: ProductDep,
    seller: SellerDep,
) -> Product:
    return await service.add(data,seller)


@router.patch("/products", response_model=ProductRead)
async def patch_product(
    id: UUID,
    body: ProductUpdate,
    service: ProductDep,
    partner: DeliveryPartnerDep,
) -> Product:
    product = await service.update(id, body, partner)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product with given ID not found",
        )
    return product


@router.get("/products/{id}/timeline", response_model=list[ProductEventRead])
async def get_product_events(
    id: UUID,
    service: ProductDep,
) -> list[ProductEventRead]:
    product = await service.get(id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product with given ID not found",
        )
    events = sorted(product.timeline, key=lambda event: event.created_at)
    return [
        ProductEventRead.model_validate(event, from_attributes=True)
        for event in events
    ]


@router.delete("/products/")
async def delete_product(
    id: UUID,_ : SellerDep,
    service: ProductDep,) -> dict[str, str]:
    deleted = await service.delete(id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product with given ID not found",
        )
    return {"details": f"Deleted the Product with ID {id}"}