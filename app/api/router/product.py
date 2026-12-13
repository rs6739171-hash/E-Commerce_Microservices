from uuid import UUID
from app.api.dependencies import ProductDep,SellerDep
from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from app.database.models import Product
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
async def patch_product(id: UUID,body: ProductUpdate,service: ProductDep,_ : SellerDep,
) -> Product:
    product = await service.update(id, body.model_dump(exclude_unset=True))
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product with given ID not found",
        )
    return product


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