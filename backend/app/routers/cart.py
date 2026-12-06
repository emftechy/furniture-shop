from fastapi import APIRouter, HTTPException, Response, status
from sqlalchemy import delete, select
from sqlalchemy.orm import selectinload

from ..deps import CurrentUser, DbSession
from ..models import CartItem, Product
from ..schemas import CartItemIn, CartItemOut, CartItemUpdate, CartOut, ProductOut

router = APIRouter(prefix="/cart", tags=["cart"])


def _build_cart(db: DbSession, user_id: int) -> CartOut:
    rows = db.scalars(
        select(CartItem)
        .where(CartItem.user_id == user_id)
        .options(selectinload(CartItem.product).selectinload(Product.category))
        .order_by(CartItem.id)
    ).all()
    items = [
        CartItemOut(
            product=ProductOut.model_validate(row.product),
            quantity=row.quantity,
            line_total_pence=row.quantity * row.product.price_pence,
        )
        for row in rows
        if row.product.is_active
    ]
    return CartOut(
        items=items,
        item_count=sum(item.quantity for item in items),
        total_pence=sum(item.line_total_pence for item in items),
    )


def _active_product(db: DbSession, product_id: int) -> Product:
    product = db.get(Product, product_id)
    if product is None or not product.is_active:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Product not found")
    return product


def _check_stock(product: Product, wanted: int) -> None:
    if wanted > product.stock:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Only {product.stock} of '{product.name}' in stock",
        )


@router.get("", response_model=CartOut)
def get_cart(db: DbSession, user: CurrentUser):
    return _build_cart(db, user.id)


@router.post("/items", response_model=CartOut)
def add_to_cart(payload: CartItemIn, db: DbSession, user: CurrentUser):
    product = _active_product(db, payload.product_id)
    item = db.scalar(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product.id)
    )
    new_quantity = payload.quantity + (item.quantity if item else 0)
    _check_stock(product, new_quantity)
    if item:
        item.quantity = new_quantity
    else:
        db.add(CartItem(user_id=user.id, product_id=product.id, quantity=new_quantity))
    db.commit()
    return _build_cart(db, user.id)


@router.patch("/items/{product_id}", response_model=CartOut)
def set_quantity(product_id: int, payload: CartItemUpdate, db: DbSession, user: CurrentUser):
    item = db.scalar(
        select(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )
    if item is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Item is not in your cart")
    _check_stock(_active_product(db, product_id), payload.quantity)
    item.quantity = payload.quantity
    db.commit()
    return _build_cart(db, user.id)


@router.delete("/items/{product_id}", response_model=CartOut)
def remove_from_cart(product_id: int, db: DbSession, user: CurrentUser):
    db.execute(delete(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id))
    db.commit()
    return _build_cart(db, user.id)


@router.delete("", status_code=status.HTTP_204_NO_CONTENT)
def clear_cart(db: DbSession, user: CurrentUser):
    db.execute(delete(CartItem).where(CartItem.user_id == user.id))
    db.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)
