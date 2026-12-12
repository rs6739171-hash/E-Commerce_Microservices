from app.database.models import Product
from sqlmodel import Session
from contextlib import asynccontextmanager
from app.database.session import create_db_tables,SessionDep
from database import Database
from typing import Any
from fastapi import Depends, FastAPI, HTTPException, status
from app.schema.models import ProductCreate, ProductRead, ProductUpdate


@asynccontextmanager
async def lifespan(app:FastAPI):
    await create_db_tables()
    yield

app = FastAPI(lifespan=lifespan)


@app.get("/products",response_model=ProductRead)
async def get_products(id:int,session: SessionDep)->Product:
    product = await session.get(Product,id)
    if product is None:
        raise HTTPException(status_code=404, detail="Product not found")
    return product


@app.post("/products", response_model=ProductRead)
async def craete_product(
    data: ProductCreate,
    session: SessionDep,
) -> Product:
    product = Product(**data.model_dump())
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return product


@app.patch("/products", response_model=ProductRead)
async def patch_product(
    id: int,
    body: ProductUpdate,
    session: SessionDep,
) -> Product:
    product = await session.get(Product, id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product with given ID not found",
        )
    product.sqlmodel_update(body.model_dump(exclude_unset=True))
    session.add(product)
    await session.commit()
    await session.refresh(product)
    return product


@app.delete("/products/{id}")
async def delete_product(
    id: int,
    session: SessionDep,
) -> dict[str, str]:
    product = await session.get(Product, id)
    if product is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Product with given ID not found",
        )
    await session.delete(product)
    await session.commit()
    return {"details": f"Deleted the Product with ID {id}"}