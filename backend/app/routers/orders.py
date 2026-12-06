from typing import List, Optional

from fastapi import APIRouter, HTTPException, Query, status
from sqlalchemy import delete, select, update
from sqlalchemy.orm import selectinload

from ..deps import AdminUser, CurrentUser, DbSession
from ..models import CartItem, Order, OrderItem, Product
from ..schemas import OrderCreate, OrderOut, OrderStatus, OrderStatusUpdate

router = APIRouter(prefix="/orders", tags=["orders"])
admin_router = APIRouter(prefix="/admin/orders", tags=["admin"])


@router.post("", response_model=OrderOut, status_code=status.HTTP_201_CREATED)
def checkout(payload: OrderCreate, db: DbSession, user: CurrentUser):
    """Turn the current cart into an order, reserve the stock and empty the cart."""
    cart_items = db.scalars(
        select(CartItem)
        .where(CartItem.user_id == user.id)
        .options(selectinload(CartItem.product))
        .order_by(CartItem.id)
    ).all()
    if not cart_items:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Your cart is empty")

    order = Order(user_id=user.id, status="pending", **payload.model_dump())
    order.country = order.country.upper()
    total = 0
    try:
        for cart_item in cart_items:
            product = cart_item.product
            # One conditional UPDATE: it only succeeds if enough stock is left, so two buyers
            # checking out at the same moment can never take the last item twice.
            result = db.execute(
                update(Product)
                .where(
                    Product.id == product.id,
                    Product.is_active.is_(True),
                    Product.stock >= cart_item.quantity,
                )
                .values(stock=Product.stock - cart_item.quantity)
                .execution_options(synchronize_session=False)
            )
            if result.rowcount != 1:
                raise HTTPException(
                    status_code=status.HTTP_409_CONFLICT,
                    detail=f"Not enough stock for '{product.name}'",
                )
            order.items.append(
                OrderItem(
                    product_id=product.id,
                    product_name=product.name,
                    unit_price_pence=product.price_pence,
                    quantity=cart_item.quantity,
                )
            )
            total += product.price_pence * cart_item.quantity
        order.total_pence = total
        db.add(order)
        db.execute(delete(CartItem).where(CartItem.user_id == user.id))
        db.commit()
    except Exception:
        # Undo every stock change made so far in this checkout.
        db.rollback()
        raise
    db.refresh(order)
    return order


@router.get("", response_model=List[OrderOut])
def my_orders(db: DbSession, user: CurrentUser):
    return db.scalars(
        select(Order)
        .where(Order.user_id == user.id)
        .options(selectinload(Order.items))
        .order_by(Order.id.desc())
    ).all()


@router.get("/{order_id}", response_model=OrderOut)
def get_order(order_id: int, db: DbSession, user: CurrentUser):
    order = db.scalar(select(Order).where(Order.id == order_id).options(selectinload(Order.items)))
    # Other people's orders look exactly like orders that do not exist.
    if order is None or (order.user_id != user.id and not user.is_admin):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    return order


# ---------- Admin ----------
@admin_router.get("", response_model=List[OrderOut])
def all_orders(
    db: DbSession,
    admin: AdminUser,
    status_filter: Optional[OrderStatus] = Query(default=None, alias="status"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
):
    query = select(Order).options(selectinload(Order.items)).order_by(Order.id.desc())
    if status_filter:
        query = query.where(Order.status == status_filter)
    return db.scalars(query.offset((page - 1) * page_size).limit(page_size)).all()


@admin_router.patch("/{order_id}/status", response_model=OrderOut)
def update_order_status(order_id: int, payload: OrderStatusUpdate, db: DbSession, admin: AdminUser):
    order = db.scalar(select(Order).where(Order.id == order_id).options(selectinload(Order.items)))
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status == "cancelled":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="A cancelled order cannot be changed")
    if payload.status == "cancelled":
        # Put the stock back on the shelf.
        for item in order.items:
            if item.product_id is not None:
                db.execute(
                    update(Product)
                    .where(Product.id == item.product_id)
                    .values(stock=Product.stock + item.quantity)
                    .execution_options(synchronize_session=False)
                )
    order.status = payload.status
    db.commit()
    db.refresh(order)
    return order
