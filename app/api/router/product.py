from pathlib import Path
from uuid import UUID
from fastapi import APIRouter, HTTPException, Request, status
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.api.dependencies import (
    DeliveryPartnerDep,
    ProductDep,
    SellerDep,
)
from app.database.models import Product
from app.schema.product_events import ProductEventRead
from app.schema.products import ProductCreate, ProductRead, ProductUpdate

router = APIRouter(tags=["Products"])
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parents[2] / "templates")
)


@router.get("/track", response_class=HTMLResponse)
async def get_tracking(
    request: Request,
    id: UUID,
    service: ProductDep,
) -> HTMLResponse:
    product = await service.get(id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")

    events = sorted(product.timeline, key=lambda e: e.created_at, reverse=True)
    partner_name = (
        product.delivery_partner.name if product.delivery_partner else "Unassigned"
    )
    status_label = (
        product.status.value.replace("_", " ").title()
        if product.status is not None
        else "Placed"
    )
    context = {
        "order_id": str(product.id),
        "product_name": product.name,
        "status_label": status_label,
        "partner_name": partner_name,
        "estimated_delivery": product.estimated_delivery.strftime("%Y-%m-%d %H:%M UTC"),
        "events": [
            {
                "status_label": e.status.value.replace("_", " ").title(),
                "created_at": e.created_at.strftime("%Y-%m-%d %H:%M UTC"),
                "description": e.description or "",
                "location": e.location,
            }
            for e in events
        ],
    }
    return templates.TemplateResponse(
        request=request,
        name="track.html",
        context=context,
    )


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