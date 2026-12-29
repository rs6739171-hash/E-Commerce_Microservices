from pathlib import Path
from typing import Literal
from uuid import UUID
from fastapi import APIRouter, Form, Query, Request
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates

from app.config import _app_settings
from app.core.exceptions import AppException, ProductNotFound
from app.api.dependencies import (
    DeliveryPartnerDep,
    ProductDep,
    ReviewServiceDep,
    SellerDep,
)
from app.database.models import Product, TagName
from app.schema.product_events import ProductEventRead
from app.schema.products import (
    ProductCreate,
    ProductIssueReport,
    ProductRead,
    ProductUpdate,
)

router = APIRouter(tags=["Products"])
templates = Jinja2Templates(
    directory=str(Path(__file__).resolve().parents[2] / "templates")
)


@router.get(
    "/track",
    response_class=HTMLResponse,
    summary="Track product shipment",
    description="Render the HTML shipment tracking page for a product order.",
    responses={404: {"description": "Product not found"}},
)
async def get_tracking(request: Request,id: UUID,service: ProductDep,) -> HTMLResponse:
    product = await service.get(id)
    if product is None:
        raise ProductNotFound()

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


@router.get(
    "/review",
    response_class=HTMLResponse,
    summary="Render product review form",
    description="Display the HTML review submission form for a delivered product token.",
)
async def get_review_form(request: Request, token: str) -> HTMLResponse:
    return templates.TemplateResponse(
        request=request,
        name="review.html",
        context={
            "app_name": _app_settings.APP_NAME,
            "action_url": f"/review?token={token}",
        },
    )


@router.post(
    "/review",
    response_class=HTMLResponse,
    summary="Submit product review",
    description="Validate the review token and save a 1–5 star rating with optional comments.",
    responses={400: {"description": "Invalid or expired review token"}, 404: {"description": "Product not found"}},
)
async def submit_review(
    request: Request,
    token: str,
    service: ReviewServiceDep,
    rating: int = Form(..., ge=1, le=5),
    comments: str | None = Form(default=None),
) -> HTMLResponse:
    try:
        review = await service.submit_review(token, rating, comments)
        return templates.TemplateResponse(
            request=request,
            name="review_result.html",
            context={
                "success": True,
                "rating": review.rating,
                "app_name": _app_settings.APP_NAME,
            },
        )
    except AppException as exc:
        return templates.TemplateResponse(
            request=request,
            name="review_result.html",
            context={
                "success": False,
                "error": exc.detail,
                "app_name": _app_settings.APP_NAME,
            },
            status_code=exc.status_code,
        )


@router.get(
    "/products",
    response_model=list[ProductRead],
    summary="List products with filtering and pagination",
    description="Return storefront products filtered by search query, tag, price range, stock availability, and sort order.",
)
async def list_products(
    service: ProductDep,
    search: str | None = Query(default=None, max_length=100),
    tag: TagName | None = Query(default=None),
    min_price: float | None = Query(default=None, ge=0),
    max_price: float | None = Query(default=None, ge=0),
    in_stock: bool = Query(default=False),
    sort: Literal["newest", "price_asc", "price_desc"] = Query(default="newest"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> list[Product]:
    return await service.list_products(
        search=search,
        tag=tag,
        min_price=min_price,
        max_price=max_price,
        in_stock=in_stock,
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.get(
    "/{id}",
    response_model=ProductRead,
    summary="Get product by ID",
    description="Retrieve full product details, timeline events, and tags by product UUID.",
    responses={404: {"description": "Product not found"}},
)
async def get_products(id: UUID, service: ProductDep) -> Product:
    product = await service.get(id)
    if product is None:
        raise ProductNotFound()
    return product


@router.post(
    "/products",
    response_model=ProductRead,
    summary="Create a new product",
    description="Create a product for the authenticated seller, assign an eligible delivery partner, and record the initial placed event.",
    response_description="Created product with assigned delivery partner and initial timeline event.",
    responses={401: {"description": "Invalid or missing seller token"}, 406: {"description": "No delivery partners available"}},
)
async def craete_product(
    data: ProductCreate,
    service: ProductDep,
    seller: SellerDep,
) -> Product:
    return await service.add(data,seller)


@router.patch(
    "/products",
    response_model=ProductRead,
    summary="Update product status or delivery estimate",
    description="Update shipment status, location, notes, or estimated delivery for an assigned delivery partner.",
    responses={403: {"description": "Not authorized to update this product"}, 404: {"description": "Product not found"}},
)
async def patch_product(
    id: UUID,
    body: ProductUpdate,
    service: ProductDep,
    partner: DeliveryPartnerDep,
) -> Product:
    product = await service.update(id, body, partner)
    if product is None:
        raise ProductNotFound("Product with given ID not found")
    return product


@router.post(
    "/products/{id}/report-issue",
    response_model=ProductRead,
    summary="Report a delivery exception",
    description="Allow the assigned delivery partner to report a damaged package, failed delivery attempt, or return to origin (instead of raising a customer refund).",
    responses={
        401: {"description": "Invalid or missing partner token"},
        403: {"description": "Not authorized for this product"},
        404: {"description": "Product not found"},
    },
)
async def report_delivery_issue(
    id: UUID,
    body: ProductIssueReport,
    service: ProductDep,
    partner: DeliveryPartnerDep,
) -> Product:
    product = await service.report_issue(id, body, partner)
    if product is None:
        raise ProductNotFound("Product with given ID not found")
    return product


@router.get(
    "/products/{id}/timeline",
    response_model=list[ProductEventRead],
    summary="Get product timeline",
    description="Return chronological shipment events for a product.",
    responses={404: {"description": "Product not found"}},
)
async def get_product_events(
    id: UUID,
    service: ProductDep,
) -> list[ProductEventRead]:
    product = await service.get(id)
    if product is None:
        raise ProductNotFound("Product with given ID not found")
    events = sorted(product.timeline, key=lambda event: event.created_at)
    return [
        ProductEventRead.model_validate(event, from_attributes=True)
        for event in events
    ]


@router.delete(
    "/products/",
    summary="Delete a product",
    description="Delete a product by ID (requires authenticated seller).",
    responses={401: {"description": "Invalid or missing seller token"}, 404: {"description": "Product not found"}},
)
async def delete_product(
    id: UUID,_ : SellerDep,
    service: ProductDep,) -> dict[str, str]:
    deleted = await service.delete(id)
    if not deleted:
        raise ProductNotFound("Product with given ID not found")
    return {"details": f"Deleted the Product with ID {id}"}


@router.get(
    "/products/tag",
    response_model=list[ProductRead],
    summary="Get products by tag",
    description="List all products associated with the specified tag.",
)
async def get_products_with_tag(
    tag_name: TagName,
    service: ProductDep,
) -> list[Product]:
    return await service.get_by_tag(tag_name)


@router.post(
    "/products/tag",
    response_model=ProductRead,
    summary="Add tag to product",
    description="Attach a tag to a product, creating the tag record if it does not already exist.",
    responses={404: {"description": "Product not found"}},
)
async def add_tag(
    id: UUID,
    tag_name: TagName,
    service: ProductDep,
) -> Product:
    return await service.add_tag(id, tag_name)


@router.delete(
    "/products/tag",
    response_model=ProductRead,
    summary="Remove tag from product",
    description="Detach a tag from a product.",
    responses={404: {"description": "Product not found"}},
)
async def remove_tag(
    id: UUID,
    tag_name: TagName,
    service: ProductDep,
) -> Product:
    return await service.remove_tag(id, tag_name)