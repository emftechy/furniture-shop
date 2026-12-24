from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import models  # noqa: F401  (registers the tables with SQLAlchemy)
from .config import get_settings
from .routers import auth, cart, orders, payments, products, uploads

settings = get_settings()


# Tables are created and changed with Alembic migrations (`alembic upgrade head`), not at start-up.
# In production set ENABLE_DOCS=false so the interactive API pages are not public.
docs = settings.enable_docs
app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    docs_url="/docs" if docs else None,
    redoc_url="/redoc" if docs else None,
    openapi_url="/openapi.json" if docs else None,
)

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
