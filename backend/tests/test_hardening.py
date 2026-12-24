import pytest

from app.config import Settings, check_production_settings
from tests.conftest import PASSWORD, add_product, make_user


def test_login_is_rate_limited(client):
    make_user("buyer@example.com")
    codes = [
        client.post("/auth/login", data={"username": "buyer@example.com", "password": "wrong-password"}).status_code
        for _ in range(11)
    ]
    assert codes[:10] == [401] * 10
    assert codes[10] == 429
    blocked = client.post("/auth/login", data={"username": "buyer@example.com", "password": PASSWORD})
    assert blocked.status_code == 429
    assert int(blocked.headers["Retry-After"]) > 0


def test_forgot_password_is_limited_per_email(client):
    codes = [client.post("/auth/forgot-password", json={"email": "victim@example.com"}).status_code for _ in range(4)]
    assert codes == [202, 202, 202, 429]


def test_registration_is_rate_limited(client):
    codes = [
        client.post(
            "/auth/register", json={"email": f"user{i}@example.com", "full_name": "Some User", "password": PASSWORD}
        ).status_code
        for i in range(11)
    ]
    assert codes[:10] == [201] * 10
    assert codes[10] == 429


def test_security_headers_are_sent(client):
    response = client.get("/health")
    assert response.headers["x-content-type-options"] == "nosniff"
    assert response.headers["x-frame-options"] == "DENY"
    assert "referrer-policy" in response.headers


def production(**overrides):
    values = dict(
        environment="production",
        secret_key="x" * 40,
        database_url="postgresql://user:pw@host:5432/db",
        frontend_url="https://shop.example.com",
    )
    values.update(overrides)
    return Settings(**values)


def test_safe_production_settings_start():
    check_production_settings(production())


@pytest.mark.parametrize(
    "overrides",
    [
        {"secret_key": "short"},
        {"secret_key": "replace-me-with-a-long-random-string-123456"},
        {"database_url": "sqlite:///./furniture.db"},
        {"frontend_url": "http://localhost:5173"},
    ],
)
def test_unsafe_production_settings_are_refused(overrides):
    with pytest.raises(RuntimeError):
        check_production_settings(production(**overrides))


def test_development_settings_are_not_checked():
    check_production_settings(Settings(environment="development", secret_key="short"))


def test_hide_and_restore_a_product(client, admin_headers, user_headers, desk):
    assert client.delete(f"/products/{desk['id']}", headers=admin_headers).status_code == 204
    assert client.get(f"/products/{desk['slug']}").status_code == 404

    hidden = client.get("/admin/products/hidden", headers=admin_headers).json()
    assert [p["id"] for p in hidden["items"]] == [desk["id"]]
    assert client.get("/admin/products/hidden", headers=user_headers).status_code == 403

    restored = client.post(f"/admin/products/{desk['id']}/restore", headers=admin_headers)
    assert restored.status_code == 200
    assert client.get(f"/products/{desk['slug']}").status_code == 200
    assert client.post(f"/admin/products/{desk['id']}/restore", headers=admin_headers).status_code == 409
    assert client.post(f"/admin/products/{desk['id']}/restore", headers=user_headers).status_code == 403
