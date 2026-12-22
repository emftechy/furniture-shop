import hashlib
import hmac
import json
import time

import stripe

from app.database import SessionLocal
from app.models import Order
from tests.conftest import SHIPPING, login, make_user

SECRET = "whsec_test"


class FakeSession:
    id = "cs_test_123"
    url = "https://checkout.stripe.com/c/pay/cs_test_123"


def place_order(client, headers, desk, quantity=1):
    client.post("/cart/items", json={"product_id": desk["id"], "quantity": quantity}, headers=headers)
    response = client.post("/orders", json=SHIPPING, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()


def fake_stripe(monkeypatch):
    calls = []

    def fake_create(**kwargs):
        calls.append(kwargs)
        return FakeSession()

    monkeypatch.setattr(stripe.checkout.Session, "create", fake_create)
    return calls


def signed(payload: dict, secret: str = SECRET):
    body = json.dumps(payload).encode()
    timestamp = int(time.time())
    digest = hmac.new(secret.encode(), f"{timestamp}.".encode() + body, hashlib.sha256).hexdigest()
    return body, {"Stripe-Signature": f"t={timestamp},v1={digest}", "Content-Type": "application/json"}


def stripe_event(event_type, order, session_id="cs_test_123", amount=None, payment_status="paid"):
    return {
        "id": "evt_test_1",
        "object": "event",
        "type": event_type,
        "data": {
            "object": {
                "id": session_id,
                "object": "checkout.session",
                "metadata": {"order_id": str(order["id"])},
                "payment_status": payment_status,
                "amount_total": order["total_pence"] if amount is None else amount,
                "currency": "gbp",
            }
        },
    }


def send(client, payload, secret=SECRET):
    body, headers = signed(payload, secret)
    return client.post("/webhooks/stripe", content=body, headers=headers)


def order_status(client, headers, order_id):
    return client.get(f"/orders/{order_id}", headers=headers).json()["status"]


def test_pay_creates_a_checkout_session(client, user_headers, desk, monkeypatch):
    calls = fake_stripe(monkeypatch)
    order = place_order(client, user_headers, desk, quantity=2)

    response = client.post(f"/orders/{order['id']}/pay", headers=user_headers)
    assert response.status_code == 200, response.text
    assert response.json()["checkout_url"] == FakeSession.url

    sent = calls[0]
    assert sent["mode"] == "payment"
    assert sent["line_items"][0]["quantity"] == 2
    assert sent["line_items"][0]["price_data"]["unit_amount"] == 32900
    assert sent["line_items"][0]["price_data"]["currency"] == "gbp"
    assert sent["metadata"] == {"order_id": str(order["id"])}
    with SessionLocal() as db:
        assert db.get(Order, order["id"]).stripe_session_id == "cs_test_123"


def test_cannot_pay_for_someone_elses_order(client, user_headers, desk, monkeypatch):
    fake_stripe(monkeypatch)
    order = place_order(client, user_headers, desk)
    make_user("other@example.com")
    other = login(client, "other@example.com")
    assert client.post(f"/orders/{order['id']}/pay", headers=other).status_code == 404


def test_pay_needs_login(client):
    assert client.post("/orders/1/pay").status_code == 401


def test_webhook_rejects_bad_or_missing_signatures(client, user_headers, desk):
    order = place_order(client, user_headers, desk)
    body, headers = signed(stripe_event("checkout.session.completed", order), secret="whsec_wrong")
    assert client.post("/webhooks/stripe", content=body, headers=headers).status_code == 400
    assert client.post("/webhooks/stripe", content=body).status_code == 400
    assert order_status(client, user_headers, order["id"]) == "pending"


def test_completed_payment_marks_order_paid_once(client, user_headers, desk):
    order = place_order(client, user_headers, desk)
    event = stripe_event("checkout.session.completed", order)

    assert send(client, event).status_code == 200
    assert send(client, event).status_code == 200  # Stripe may deliver the same event twice
    paid = client.get(f"/orders/{order['id']}", headers=user_headers).json()
    assert paid["status"] == "paid"
    assert paid["paid_at"] is not None


def test_wrong_amount_is_not_marked_paid(client, user_headers, desk):
    order = place_order(client, user_headers, desk)
    send(client, stripe_event("checkout.session.completed", order, amount=100))
    assert order_status(client, user_headers, order["id"]) == "pending"


def test_unpaid_session_is_ignored(client, user_headers, desk):
    order = place_order(client, user_headers, desk)
    send(client, stripe_event("checkout.session.completed", order, payment_status="unpaid"))
    assert order_status(client, user_headers, order["id"]) == "pending"


def test_expired_session_cancels_order_and_restocks(client, user_headers, desk, monkeypatch):
    fake_stripe(monkeypatch)
    order = place_order(client, user_headers, desk, quantity=2)
    client.post(f"/orders/{order['id']}/pay", headers=user_headers)
    assert client.get(f"/products/{desk['slug']}").json()["stock"] == 3

    assert send(client, stripe_event("checkout.session.expired", order)).status_code == 200
    assert order_status(client, user_headers, order["id"]) == "cancelled"
    assert client.get(f"/products/{desk['slug']}").json()["stock"] == 5


def test_old_expired_session_does_not_cancel_a_retry(client, user_headers, desk, monkeypatch):
    fake_stripe(monkeypatch)
    order = place_order(client, user_headers, desk)
    client.post(f"/orders/{order['id']}/pay", headers=user_headers)  # current session is cs_test_123

    send(client, stripe_event("checkout.session.expired", order, session_id="cs_test_OLD"))
    assert order_status(client, user_headers, order["id"]) == "pending"


def test_expired_event_does_not_cancel_a_paid_order(client, user_headers, desk, monkeypatch):
    fake_stripe(monkeypatch)
    order = place_order(client, user_headers, desk)
    client.post(f"/orders/{order['id']}/pay", headers=user_headers)
    send(client, stripe_event("checkout.session.completed", order))
    send(client, stripe_event("checkout.session.expired", order))
    assert order_status(client, user_headers, order["id"]) == "paid"


def test_cannot_pay_twice(client, user_headers, desk, monkeypatch):
    fake_stripe(monkeypatch)
    order = place_order(client, user_headers, desk)
    send(client, stripe_event("checkout.session.completed", order))
    assert client.post(f"/orders/{order['id']}/pay", headers=user_headers).status_code == 409
