from typing import Any
from fastapi import FastAPI, HTTPException, status

from schema.models import ProductCreate, ProductRead, ProductUpdate
app = FastAPI()

products: dict[int, dict[str, Any]] = {
    1001: {"name": "Wireless Mouse", "price": 18.99, "stock": 42},
    1002: {"name": "Mechanical Keyboard", "price": 64.99, "stock": 18},
    1003: {"name": "USB-C Hub", "price": 29.99, "stock": 35},
    1004: {"name": "Laptop Stand", "price": 39.99, "stock": 12},
    1005: {"name": "Webcam", "price": 54.99, "stock": 25},
    1006: {"name": "Bluetooth Speaker", "price": 44.99, "stock": 30},
    1007: {"name": "External SSD", "price": 89.99, "stock": 10},
}

@app.get("/products")
def get_products(id:int)->dict[str,Any]:
    if id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    return products[id]


@app.post("/products", status_code=status.HTTP_201_CREATED, response_model=ProductRead)
def create_product(product: ProductCreate) -> ProductRead:
    new_id = max(products.keys(), default=1000) + 1
    products[new_id] = product.model_dump()
    return ProductRead.model_validate(products[new_id])


@app.put("/products/{id}", response_model=ProductRead)
def replace_product(id: int, product: ProductCreate) -> ProductRead:
    if id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    products[id] = product.model_dump()
    return ProductRead.model_validate(products[id])


@app.patch("/products/{id}", response_model=ProductRead)
def update_product(id: int, product: ProductUpdate) -> ProductRead:
    if id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    updates = product.model_dump(exclude_unset=True)
    products[id].update(updates)
    return ProductRead.model_validate(products[id])


@app.delete("/products/{id}")
def delete_product(id: int) -> dict[str, Any]:
    if id not in products:
        raise HTTPException(status_code=404, detail="Product not found")
    deleted = products.pop(id)
    return {"detail": "Product deleted", "id": id, "product": deleted}
