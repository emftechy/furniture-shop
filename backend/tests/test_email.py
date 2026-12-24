from urllib.parse import parse_qs, urlparse

import jwt
import pytest

from app import mailer
from app.config import get_settings
from app.security import create_access_token
from tests.conftest import PASSWORD, SHIPPING, login, make_user
from tests.test_payments import place_order, send, stripe_event


@pytest.fixture
def outbox(monkeypatch):
    sent = []
    monkeypatch.setattr(mailer, "send_email", lambda to, subject, html, text="": sent.append((to, subject, text)))
    return sent


def token_from(outbox):
    text = outbox[-1][2]
    link = next(word for word in text.split() if "reset-password?token=" in word)
    return parse_qs(urlparse(link).query)["token"][0]


def test_forgot_password_sends_a_link_and_reset_works_once(client, outbox):
    make_user("buyer@example.com")
    response = client.post("/auth/forgot-password", json={"email": "Buyer@Example.com"})
    assert response.status_code == 202
    assert outbox[0][0] == "buyer@example.com"

    token = token_from(outbox)
    reset = client.post("/auth/reset-password", json={"token": token, "password": "a-brand-new-password"})
    assert reset.status_code == 200, reset.text

    assert client.post("/auth/login", data={"username": "buyer@example.com", "password": PASSWORD}).status_code == 401
    assert client.post("/auth/login", data={"username": "buyer@example.com", "password": "a-brand-new-password"}).status_code == 200
    # The same link cannot be used a second time.
    again = client.post("/auth/reset-password", json={"token": token, "password": "another-password-1"})
    assert again.status_code == 400


def test_unknown_email_gets_the_same_reply_and_no_email(client, outbox):
    known = client.post("/auth/forgot-password", json={"email": "nobody@example.com"})
    make_user("buyer@example.com")
    other = client.post("/auth/forgot-password", json={"email": "buyer@example.com"})
    assert known.status_code == other.status_code == 202
    assert known.json() == other.json()
    assert len(outbox) == 1  # only the real account got an email


def test_bad_and_foreign_tokens_are_rejected(client, outbox):
    make_user("buyer@example.com")
    assert client.post("/auth/reset-password", json={"token": "not-a-real-token", "password": "password123"}).status_code == 400
    # A normal login token must not work as a reset token.
    login_token = create_access_token("1")
    assert client.post("/auth/reset-password", json={"token": login_token, "password": "password123"}).status_code == 400
    # An expired reset token is refused.
    settings = get_settings()
    expired = jwt.encode({"sub": "1", "fp": "x", "exp": 1}, settings.secret_key + ":password-reset", algorithm="HS256")
    assert client.post("/auth/reset-password", json={"token": expired, "password": "password123"}).status_code == 400


def test_reset_token_cannot_be_used_to_log_in(client, outbox):
    make_user("buyer@example.com")
    client.post("/auth/forgot-password", json={"email": "buyer@example.com"})
    token = token_from(outbox)
    response = client.get("/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401


def test_paid_order_sends_one_confirmation_email(client, user_headers, desk, outbox):
    order = place_order(client, user_headers, desk, quantity=2)
    event = stripe_event("checkout.session.completed", order)
    send(client, event)
    send(client, event)  # Stripe delivering twice must not email twice
    confirmations = [m for m in outbox if "confirmed" in m[1]]
    assert len(confirmations) == 1
    assert confirmations[0][0] == "buyer@example.com"
    assert f"order #{order['id']}" in confirmations[0][2]
    assert "£658.00" in confirmations[0][2]
