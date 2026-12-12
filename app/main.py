from app.api.router import product
from contextlib import asynccontextmanager
from app.database.session import create_db_tables
from fastapi import Depends, FastAPI, HTTPException, status

@asynccontextmanager
async def lifespan(app:FastAPI):
    await create_db_tables()
    yield

app = FastAPI(lifespan=lifespan)
app.include_router(product.router)