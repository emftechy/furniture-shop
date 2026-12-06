# Furniture Store API

FastAPI backend for an online shop selling furniture and office desks. The planned front end is React (Vite) with Tailwind CSS, and the production database is PostgreSQL.

Prices are whole **pence** (`32900` means 329.00 GBP), so there are no rounding errors. The React app divides by 100 when it shows a price.

## Run it locally (macOS)

Use Python 3.11 or newer if you can (`python3 --version`). The code avoids newer syntax, but the latest FastAPI and Pydantic releases may not install on Python 3.9. If pip refuses, install a newer Python (`brew install python@3.12`) and use `python3.12` below.

```bash
cd furniture-api
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements-dev.txt

cp .env.example .env
# open .env and set SECRET_KEY, using the command written in that file

python -m scripts.seed                          # sample categories and products
python -m scripts.create_admin you@example.com  # asks for a password at a hidden prompt

uvicorn app.main:app --reload
```

Open http://127.0.0.1:8000/docs for the interactive API docs. Click **Authorize** and log in with your admin email and password to try the admin endpoints.

The default `DATABASE_URL` is a local SQLite file, so nothing you do here touches a live database. Keep it that way for development.

## Run the tests

```bash
pytest
```

The tests use an in-memory database and never read your `.env` database setting.

## Endpoints

| Method and path | Who | What it does |
|---|---|---|
| `POST /auth/register` | anyone | Create an account |
| `POST /auth/login` | anyone | Get a bearer token (form fields `username` = email, `password`) |
| `GET /auth/me` | logged in | Current user |
| `GET /categories` | anyone | List categories |
| `POST /categories` | admin | Create a category |
| `GET /products` | anyone | Search and filter: `q`, `category`, `min_price`, `max_price`, `in_stock`, `sort`, `page`, `page_size` |
| `GET /products/{slug}` | anyone | One product |
| `POST /products` | admin | Create a product |
| `PATCH /products/{id}` | admin | Change some fields |
| `DELETE /products/{id}` | admin | Hide a product (soft delete) |
| `GET /cart` | logged in | Your cart with totals |
| `POST /cart/items` | logged in | Add a product |
| `PATCH /cart/items/{product_id}` | logged in | Set a quantity |
| `DELETE /cart/items/{product_id}` | logged in | Remove a product |
| `DELETE /cart` | logged in | Empty the cart |
| `POST /orders` | logged in | Checkout: turns the cart into an order and reserves stock |
| `GET /orders`, `GET /orders/{id}` | logged in | Your orders |
| `GET /admin/orders` | admin | All orders, optional `status` filter |
| `PATCH /admin/orders/{id}/status` | admin | Change status. Cancelling puts stock back |
| `GET /health` | anyone | Health check |

## How checkout stays safe

Checkout uses one conditional `UPDATE ... WHERE stock >= quantity` per item. If two buyers try to take the last desk at the same moment, only one succeeds, and the other gets a clear "not enough stock" error with nothing changed. Order lines store the product name and price at purchase time, so editing a product later never changes old orders.

## Deploying to Railway (later)

1. Create a **new** PostgreSQL service for this project. Do not reuse the GistBlog database.
2. Set `SECRET_KEY`, `DATABASE_URL` and `CORS_ORIGINS` as service variables.
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

See `ROADMAP.md` for what comes next.
