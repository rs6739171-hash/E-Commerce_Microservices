from app.api import routers
from app.core.exceptions import add_exception_handlers
from contextlib import asynccontextmanager
from app.database.session import create_db_tables
from fastapi import Depends, FastAPI

@asynccontextmanager
async def lifespan(app:FastAPI):
    await create_db_tables()
    yield

app = FastAPI(lifespan=lifespan)
add_exception_handlers(app)
app.include_router(routers.router)