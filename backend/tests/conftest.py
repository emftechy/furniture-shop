import os

# These must be set before the app is imported, so tests never touch a real database.
os.environ["SECRET_KEY"] = "test-secret-key-used-only-by-the-test-suite"
os.environ["DATABASE_URL"] = "sqlite://"
os.environ["STRIPE_SECRET_KEY"] = "sk_test_dummy"
os.environ["STRIPE_WEBHOOK_SECRET"] = "whsec_test"
os.environ["CLOUDINARY_CLOUD_NAME"] = "demo"
os.environ["CLOUDINARY_API_KEY"] = "123"
os.environ["CLOUDINARY_API_SECRET"] = "secret"
os.environ["RESEND_API_KEY"] = ""
os.environ["FRONTEND_URL"] = "http://localhost:5173"

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from app.database import Base, SessionLocal, engine  # noqa: E402
from app.main import app  # noqa: E402
from app.models import User  # noqa: E402
from app.security import hash_password  # noqa: E402

PASSWORD = "password123"

SHIPPING = {
    "full_name": "Test Buyer",
    "address_line1": "1 High Street",
    "city": "Bolton",
    "postcode": "BL1 1AA",
    "country": "GB",
}


@pytest.fixture(autouse=True)
def fresh_database():
    Base.metadata.drop_all(engine)
    Base.metadata.create_all(engine)
    yield


@pytest.fixture(autouse=True)
def reset_rate_limits():
    from app.ratelimit import limiter

    limiter.reset()
    yield


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def make_user(email: str, admin: bool = False) -> None:
    with SessionLocal() as db:
        db.add(User(email=email, full_name="Test User", hashed_password=hash_password(PASSWORD), is_admin=admin))
        db.commit()


def login(client: TestClient, email: str) -> dict:
    response = client.post("/auth/login", data={"username": email, "password": PASSWORD})
    assert response.status_code == 200, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin_headers(client):
    make_user("admin@example.com", admin=True)
    return login(client, "admin@example.com")


@pytest.fixture
def user_headers(client):
    make_user("buyer@example.com")
    return login(client, "buyer@example.com")


def add_product(client, admin_headers, name="Oak Standing Desk", category="Desks", price=32900, stock=5):
    categories = client.get("/categories").json()
    match = [c for c in categories if c["name"] == category]
    if match:
        category_id = match[0]["id"]
    else:
        created = client.post("/categories", json={"name": category}, headers=admin_headers)
        assert created.status_code == 201, created.text
        category_id = created.json()["id"]
    response = client.post(
        "/products",
        json={"name": name, "description": f"{name} for the office", "price_pence": price,
              "stock": stock, "category_id": category_id, "width_cm": 140},
        headers=admin_headers,
    )
    assert response.status_code == 201, response.text
    return response.json()


@pytest.fixture
def desk(client, admin_headers):
    return add_product(client, admin_headers)
