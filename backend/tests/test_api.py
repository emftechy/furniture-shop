from tests.conftest import PASSWORD, SHIPPING, add_product


# ---------- Auth ----------
def test_register_login_and_me(client):
    response = client.post(
        "/auth/register",
        json={"email": "New@Example.com", "full_name": "New Buyer", "password": PASSWORD},
    )
    assert response.status_code == 201
    assert response.json()["email"] == "new@example.com"
    assert response.json()["is_admin"] is False

    token = client.post("/auth/login", data={"username": "new@example.com", "password": PASSWORD}).json()
    me = client.get("/auth/me", headers={"Authorization": f"Bearer {token['access_token']}"})
    assert me.status_code == 200
    assert me.json()["full_name"] == "New Buyer"


def test_duplicate_email_and_wrong_password(client):
    payload = {"email": "a@example.com", "full_name": "Person A", "password": PASSWORD}
    assert client.post("/auth/register", json=payload).status_code == 201
    assert client.post("/auth/register", json=payload).status_code == 409
    bad = client.post("/auth/login", data={"username": "a@example.com", "password": "wrong-password"})
    assert bad.status_code == 401


def test_cart_needs_login(client):
    assert client.get("/cart").status_code == 401


# ---------- Products ----------
def test_only_admins_can_create_products(client, user_headers):
    payload = {"name": "Chair", "price_pence": 1000, "stock": 1, "category_id": 1}
    assert client.post("/products", json=payload).status_code == 401
    assert client.post("/products", json=payload, headers=user_headers).status_code == 403


def test_product_listing_filters_sort_and_paging(client, admin_headers):
    add_product(client, admin_headers, "Oak Standing Desk", "Desks", 32900)
    add_product(client, admin_headers, "Compact Desk", "Desks", 12900)
    add_product(client, admin_headers, "Mesh Office Chair", "Office Chairs", 15900)

    everything = client.get("/products").json()
    assert everything["total"] == 3

    assert client.get("/products?q=oak").json()["total"] == 1
    assert client.get("/products?category=desks").json()["total"] == 2
    assert client.get("/products?max_price=16000").json()["total"] == 2

    cheapest_first = client.get("/products?sort=price_asc").json()["items"]
    assert [p["price_pence"] for p in cheapest_first] == [12900, 15900, 32900]

    page_two = client.get("/products?page=2&page_size=2").json()
    assert page_two["total"] == 3
    assert len(page_two["items"]) == 1


def test_product_update_and_soft_delete(client, admin_headers, desk):
    updated = client.patch(f"/products/{desk['id']}", json={"price_pence": 29900}, headers=admin_headers)
    assert updated.status_code == 200
    assert updated.json()["price_pence"] == 29900
    assert updated.json()["slug"] == desk["slug"]

    assert client.delete(f"/products/{desk['id']}", headers=admin_headers).status_code == 204
    assert client.get(f"/products/{desk['slug']}").status_code == 404
    assert client.get("/products").json()["total"] == 0


# ---------- Cart ----------
def test_cart_add_update_remove(client, user_headers, desk):
    cart = client.post("/cart/items", json={"product_id": desk["id"], "quantity": 2}, headers=user_headers).json()
    assert cart["item_count"] == 2
    assert cart["total_pence"] == 2 * 32900

    cart = client.post("/cart/items", json={"product_id": desk["id"], "quantity": 1}, headers=user_headers).json()
    assert cart["items"][0]["quantity"] == 3

    cart = client.patch(f"/cart/items/{desk['id']}", json={"quantity": 1}, headers=user_headers).json()
    assert cart["total_pence"] == 32900

    cart = client.delete(f"/cart/items/{desk['id']}", headers=user_headers).json()
    assert cart["items"] == []


def test_cannot_put_more_than_stock_in_cart(client, user_headers, desk):
    response = client.post("/cart/items", json={"product_id": desk["id"], "quantity": 6}, headers=user_headers)
    assert response.status_code == 409


# ---------- Orders ----------
def test_checkout_reduces_stock_and_clears_cart(client, user_headers, desk):
    client.post("/cart/items", json={"product_id": desk["id"], "quantity": 2}, headers=user_headers)

    response = client.post("/orders", json=SHIPPING, headers=user_headers)
    assert response.status_code == 201, response.text
    order = response.json()
    assert order["status"] == "pending"
    assert order["total_pence"] == 2 * 32900
    assert order["items"][0]["product_name"] == desk["name"]
    assert order["items"][0]["quantity"] == 2

    assert client.get("/cart", headers=user_headers).json()["items"] == []
    assert client.get(f"/products/{desk['slug']}").json()["stock"] == 3
    assert [o["id"] for o in client.get("/orders", headers=user_headers).json()] == [order["id"]]


def test_checkout_with_empty_cart_fails(client, user_headers):
    assert client.post("/orders", json=SHIPPING, headers=user_headers).status_code == 400


def test_checkout_fails_when_stock_has_gone(client, admin_headers, user_headers, desk):
    client.post("/cart/items", json={"product_id": desk["id"], "quantity": 2}, headers=user_headers)
    client.patch(f"/products/{desk['id']}", json={"stock": 1}, headers=admin_headers)

    assert client.post("/orders", json=SHIPPING, headers=user_headers).status_code == 409
    # Nothing changed: the stock is untouched and the item is still in the cart.
    assert client.get(f"/products/{desk['slug']}").json()["stock"] == 1
    assert client.get("/cart", headers=user_headers).json()["item_count"] == 2


def test_other_users_cannot_see_an_order(client, user_headers, desk):
    from tests.conftest import login, make_user

    client.post("/cart/items", json={"product_id": desk["id"], "quantity": 1}, headers=user_headers)
    order = client.post("/orders", json=SHIPPING, headers=user_headers).json()

    make_user("other@example.com")
    other_headers = login(client, "other@example.com")
    assert client.get(f"/orders/{order['id']}", headers=other_headers).status_code == 404
    assert client.get(f"/orders/{order['id']}", headers=user_headers).status_code == 200


def test_cancelling_an_order_restocks_items(client, admin_headers, user_headers, desk):
    client.post("/cart/items", json={"product_id": desk["id"], "quantity": 2}, headers=user_headers)
    order = client.post("/orders", json=SHIPPING, headers=user_headers).json()
    assert client.get(f"/products/{desk['slug']}").json()["stock"] == 3

    response = client.patch(f"/admin/orders/{order['id']}/status", json={"status": "cancelled"}, headers=admin_headers)
    assert response.status_code == 200
    assert response.json()["status"] == "cancelled"
    assert client.get(f"/products/{desk['slug']}").json()["stock"] == 5

    again = client.patch(f"/admin/orders/{order['id']}/status", json={"status": "paid"}, headers=admin_headers)
    assert again.status_code == 409


def test_admin_orders_are_admin_only(client, user_headers):
    assert client.get("/admin/orders", headers=user_headers).status_code == 403
