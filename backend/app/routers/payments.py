import logging
from datetime import datetime, timedelta, timezone

import stripe
from fastapi import APIRouter, BackgroundTasks, HTTPException, Request, status
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from .. import mailer
from ..config import get_settings
from ..deps import CurrentUser, DbSession
from ..models import Order, Product, User
from ..schemas import CheckoutSessionOut

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/orders", tags=["payments"])
webhook_router = APIRouter(prefix="/webhooks", tags=["payments"])


@router.post("/{order_id}/pay", response_model=CheckoutSessionOut)
def pay_for_order(order_id: int, db: DbSession, user: CurrentUser):
    """Create a Stripe Checkout Session for a pending order and return the page to send the customer to."""
    settings = get_settings()
    if not settings.stripe_secret_key:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail="Payments are not configured")

    order = db.scalar(
        select(Order).where(Order.id == order_id, Order.user_id == user.id).options(selectinload(Order.items))
    )
    if order is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Order not found")
    if order.status != "pending":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="This order is not waiting for payment")

    expires_at = datetime.now(timezone.utc) + timedelta(minutes=max(settings.checkout_expiry_minutes, 30))
    base = settings.frontend_url.rstrip("/")
    try:
        session = stripe.checkout.Session.create(
            api_key=settings.stripe_secret_key,
            mode="payment",
            client_reference_id=str(order.id),
            customer_email=user.email,
            metadata={"order_id": str(order.id)},
            line_items=[
                {
                    "quantity": item.quantity,
                    "price_data": {
                        "currency": "gbp",
                        # Prices are already whole pence, which is exactly what Stripe expects.
                        "unit_amount": item.unit_price_pence,
                        "product_data": {"name": item.product_name},
                    },
                }
                for item in order.items
            ],
            success_url=f"{base}/checkout/success?order_id={order.id}",
            cancel_url=f"{base}/checkout/cancelled?order_id={order.id}",
            expires_at=int(expires_at.timestamp()),
        )
    except stripe.StripeError:
        logger.exception("Stripe could not create a Checkout Session for order %s", order.id)
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="The payment provider is unavailable")

    order.stripe_session_id = session.id
    db.commit()
    return CheckoutSessionOut(checkout_url=session.url)


def _restock(db, order: Order) -> None:
    for item in order.items:
        if item.product_id is not None:
            db.execute(
                update(Product)
                .where(Product.id == item.product_id)
                .values(stock=Product.stock + item.quantity)
                .execution_options(synchronize_session=False)
            )


def _order_from_session(db, session) -> "Order | None":
    try:
        order_id = int(session["metadata"]["order_id"])
    except (KeyError, TypeError, ValueError):
        return None
    return db.scalar(select(Order).where(Order.id == order_id).options(selectinload(Order.items)))


@webhook_router.post("/stripe")
async def stripe_webhook(request: Request, db: DbSession, background: BackgroundTasks):
    """Stripe calls this when a payment finishes. The signature proves the call really came from Stripe."""
    settings = get_settings()
    payload = await request.body()
    signature = request.headers.get("stripe-signature")
    if not settings.stripe_webhook_secret or not signature:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Missing signature")
    try:
        event = stripe.Webhook.construct_event(payload, signature, settings.stripe_webhook_secret)
    except (ValueError, stripe.SignatureVerificationError):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid signature")

    event_type = event["type"]
    session = event["data"]["object"]

    if event_type == "checkout.session.completed" and session["payment_status"] == "paid":
        order = _order_from_session(db, session)
        if order is None:
            logger.warning("Paid session %s has no matching order", session["id"])
        elif order.status == "pending":
            if session["amount_total"] != order.total_pence or session["currency"] != "gbp":
                # Never mark an order paid if the money does not match. Look at it by hand.
                logger.error("Amount mismatch on order %s: Stripe took %s", order.id, session["amount_total"])
            else:
                order.status = "paid"
                order.paid_at = datetime.now(timezone.utc)
                db.commit()
                # Only reached on the first delivery of the event, so the customer gets one email.
                buyer = db.get(User, order.user_id)
                if buyer is not None:
                    subject, html, text = mailer.order_confirmation_email(order, buyer.full_name)
                    background.add_task(mailer.send_email, buyer.email, subject, html, text)
        elif order.status == "cancelled":
            # Paid after the order was cancelled: needs a manual refund from the Stripe dashboard.
            logger.error("Order %s was paid after being cancelled (session %s)", order.id, session["id"])
        # Any other status means we already processed this event, so doing nothing is correct.

    elif event_type == "checkout.session.expired":
        order = _order_from_session(db, session)
        # Only the latest session counts, so an old expired session cannot cancel a retried payment.
        if order is not None and order.status == "pending" and order.stripe_session_id == session["id"]:
            _restock(db, order)
            order.status = "cancelled"
            db.commit()

    return {"received": True}
