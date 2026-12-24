from typing import List, Literal, Optional

from fastapi import APIRouter, HTTPException, Query, Response, status
from sqlalchemy import func, or_, select
from sqlalchemy.orm import selectinload

from ..deps import AdminUser, DbSession
from ..models import Category, Product
from ..schemas import (
    CategoryCreate,
    CategoryOut,
    ProductCreate,
    ProductOut,
    ProductPage,
    ProductUpdate,
)
from ..utils import slugify, unique_slug

router = APIRouter(prefix="/products", tags=["products"])
category_router = APIRouter(prefix="/categories", tags=["categories"])
admin_router = APIRouter(prefix="/admin/products", tags=["admin"])


# ---------- Categories ----------
@category_router.get("", response_model=List[CategoryOut])
def list_categories(db: DbSession):
    return db.scalars(select(Category).order_by(Category.name)).all()


@category_router.post("", response_model=CategoryOut, status_code=status.HTTP_201_CREATED)
def create_category(payload: CategoryCreate, db: DbSession, admin: AdminUser):
    exists = db.scalar(select(Category).where(func.lower(Category.name) == payload.name.lower()))
    if exists:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A category with this name already exists")
    category = Category(
        name=payload.name,
        slug=unique_slug(db, Category, slugify(payload.name)),
        description=payload.description,
    )
    db.add(category)
    db.commit()
    db.refresh(category)
    return category


# ---------- Products (public) ----------
@router.get("", response_model=ProductPage)
def list_products(
    db: DbSession,
    q: Optional[str] = Query(default=None, max_length=100, description="Search name and description"),
    category: Optional[str] = Query(default=None, description="Category slug, e.g. desks"),
    min_price: Optional[int] = Query(default=None, ge=0, description="In pence"),
    max_price: Optional[int] = Query(default=None, ge=0, description="In pence"),
    in_stock: bool = False,
    sort: Literal["newest", "price_asc", "price_desc", "name"] = "newest",
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=12, ge=1, le=60),
):
    filters = select(Product).where(Product.is_active.is_(True))
    if q:
        like = f"%{q}%"
        filters = filters.where(or_(Product.name.ilike(like), Product.description.ilike(like)))
    if category:
        filters = filters.join(Category, Product.category_id == Category.id).where(Category.slug == category)
    if min_price is not None:
        filters = filters.where(Product.price_pence >= min_price)
    if max_price is not None:
        filters = filters.where(Product.price_pence <= max_price)
    if in_stock:
        filters = filters.where(Product.stock > 0)

    total = db.scalar(select(func.count()).select_from(filters.subquery())) or 0

    order_by = {
        "newest": Product.id.desc(),
        "price_asc": Product.price_pence.asc(),
        "price_desc": Product.price_pence.desc(),
        "name": Product.name.asc(),
    }[sort]
    rows = db.scalars(
        filters.options(selectinload(Product.category))
        .order_by(order_by, Product.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    items = [ProductOut.model_validate(row) for row in rows]
    return ProductPage(items=items, total=total, page=page, page_size=page_size)


@router.get("/{slug}", response_model=ProductOut)
def get_product(slug: str, db: DbSession):
    product = db.scalar(
        select(Product)
        .options(selectinload(Product.category))
        .where(Product.slug == slug, Product.is_active.is_(True))
    )
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


# ---------- Products (admin only) ----------
@router.post("", response_model=ProductOut, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: DbSession, admin: AdminUser):
    if db.get(Category, payload.category_id) is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category does not exist")
    product = Product(**payload.model_dump(), slug=unique_slug(db, Product, slugify(payload.name)))
    db.add(product)
    db.commit()
    return db.scalar(select(Product).options(selectinload(Product.category)).where(Product.id == product.id))


@router.patch("/{product_id}", response_model=ProductOut)
def update_product(product_id: int, payload: ProductUpdate, db: DbSession, admin: AdminUser):
    product = db.get(Product, product_id)
    if product is None or not product.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    # Only fields that were sent (and are not null) are changed. The slug is kept so links never break.
    changes = payload.model_dump(exclude_unset=True, exclude_none=True)
    if "category_id" in changes and db.get(Category, changes["category_id"]) is None:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Category does not exist")
    for field, value in changes.items():
        setattr(product, field, value)
    db.commit()
    return db.scalar(select(Product).options(selectinload(Product.category)).where(Product.id == product_id))


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: int, db: DbSession, admin: AdminUser):
    """Soft delete: hides the product from the shop but keeps it for past orders."""
    product = db.get(Product, product_id)
    if product is None or not product.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    product.is_active = False
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


# ---------- Hidden products (admin only) ----------
@admin_router.get("/hidden", response_model=ProductPage)
def list_hidden_products(
    db: DbSession,
    admin: AdminUser,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=15, ge=1, le=60),
):
    filters = select(Product).where(Product.is_active.is_(False))
    total = db.scalar(select(func.count()).select_from(filters.subquery())) or 0
    rows = db.scalars(
        filters.options(selectinload(Product.category))
        .order_by(Product.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ProductPage(items=[ProductOut.model_validate(r) for r in rows], total=total, page=page, page_size=page_size)


@admin_router.post("/{product_id}/restore", response_model=ProductOut)
def restore_product(product_id: int, db: DbSession, admin: AdminUser):
    product = db.get(Product, product_id)
    if product is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    if product.is_active:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This product is already visible")
    product.is_active = True
    db.commit()
    return db.scalar(select(Product).options(selectinload(Product.category)).where(Product.id == product_id))
