from typing import Annotated
from fastapi import APIRouter, Depends, HTTPException, status

from app.database.models import Product
from app.database.session import ServiceDep
from app.schema.products import ProductCreate, ProductRead, ProductUpdate
from app.services.product import ProductService

router = APIRouter(tags=["Products"])


@router.get("/products", response_model=ProductRead)
async def get_products(id: int, service: ServiceDep) -> Product:
    product = await service.get(id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@router.post("/products", response_model=ProductRead)
async def craete_product(
    data: ProductCreate,
    service: ServiceDep,
) -> Product:
    return await service.add(data)


@router.patch("/products", response_model=ProductRead)
async def patch_product(id: int,body: ProductUpdate,service: ServiceDep,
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
    id: int,
    service: ServiceDep,) -> dict[str, str]:
    deleted = await service.delete(id)
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product with given ID not found",
        )
    return {"details": f"Deleted the Product with ID {id}"}