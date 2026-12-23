from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (registers the tables with SQLAlchemy)
from .config import get_settings
from .database import Base, engine
from .routers import auth, cart, orders, payments, products, uploads

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Creates any missing tables. Once the schema changes often, switch to Alembic migrations.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title=settings.app_name, version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(products.category_router)
app.include_router(products.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(orders.admin_router)
app.include_router(uploads.router)
app.include_router(payments.router)
app.include_router(payments.webhook_router)


@app.get("/health", tags=["meta"])
def health():
    return {"status": "ok"}
