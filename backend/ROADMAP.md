# Roadmap: furniture shop (React + Vite + Tailwind, FastAPI, PostgreSQL)

Each phase ends with something you can run, show and commit. Do them in order.

## Phase 1: Backend foundation (done in this scaffold)
- Accounts with JWT login, admin role
- Categories and products with search, filters, sorting and paging
- Cart and checkout with safe stock handling
- Orders, admin order management, automated tests

**Your step:** run it locally using the README, seed the data, try every endpoint in `/docs`, and run `pytest`. Push to a new GitHub repository.

## Phase 2: Storefront (React + Vite + Tailwind)
1. `npm create vite@latest furniture-web -- --template react`, then add Tailwind CSS.
2. Set up React Router and one small API helper that adds the token and handles errors.
3. Pages, in this order: product list (with the category, price and search filters), product detail, register and login, cart, checkout form, "my orders".
4. Keep the token in memory plus `localStorage` for now, and a cart badge in the header.

Done when you can register, add a desk to the cart, check out and see the order.

## Phase 3: Payments (Stripe, test mode)
1. Add `POST /payments/checkout-session` that creates a Stripe Checkout Session from an order.
2. Add a webhook endpoint that verifies Stripe's signature and sets the order to `paid`.
3. Redirect the buyer to Stripe, and back to a "thank you" page.

Use test cards only. Never log or store card details.

## Phase 4: Admin dashboard (React)
1. Admin-only routes: product table with add, edit and hide.
2. Order list with status changes.
3. Product images: upload to Cloudinary (or S3), store the URL in `image_url`.

## Phase 5: Make it production-ready
1. Alembic migrations instead of `create_all`.
2. Rate limiting on login and register, and password reset by email.
3. Order confirmation emails.
4. Better product data: several images, variants (size, colour), reviews.
5. GitHub Actions to run the tests on every push.
6. Deploy the API and the database on Railway, and the React app on Vercel or Netlify, then set `CORS_ORIGINS` to the live domain.

## Decisions to make along the way
- Delivery cost: flat rate, free over a threshold, or by weight.
- Whether guests can check out without an account.
- VAT: UK prices normally include it, so decide how it appears on invoices.
