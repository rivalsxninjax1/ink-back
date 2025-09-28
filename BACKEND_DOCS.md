Backend (Django) – Setup, Auth, and API Guide

Overview
- This repository is cleaned to include only the backend API and admin. No storefront or React admin is shipped here.
- You interact with this backend via REST APIs (JWT or session), Django Admin, and auto-generated OpenAPI docs.

Quick Start
- Prereqs: Python 3.11+, PostgreSQL (recommended), or SQLite for local dev, Redis for Celery (optional but recommended).
- Clone and enter the repo:
  - git clone <repo>
  - cd knk-back
- Create and activate virtualenv:
  - python3 -m venv .venv
  - source .venv/bin/activate
- Install dependencies:
  - pip install --upgrade pip
  - pip install -r requirements.txt
  - pip install -r requirements/dev.txt  # tests & linting
- Environment variables: copy `.env` (or create). Minimum required:
  - cp .env.example .env
  - DJANGO_SECRET_KEY=your-secret
  - DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
  - DEBUG=1
  - SITE_URL=http://localhost:8000
  - CORS_ALLOWED_ORIGINS=http://localhost:3000
  - For Postgres (recommended):
    - PG_NAME=rms
    - PG_USER=postgres
    - PG_PASSWORD=postgres
    - PG_HOST=127.0.0.1
    - PG_PORT=5432
  - For Stripe (if using payments): STRIPE_PUBLIC_KEY, STRIPE_SECRET_KEY, STRIPE_WEBHOOK_SECRET
- Run migrations and create a superuser:
  - python manage.py migrate
  - python manage.py createsuperuser
- Start the server:
  - python manage.py runserver 0.0.0.0:8000
- Optional: run Celery workers (needs Redis):
  - export CELERY_BROKER_URL=redis://127.0.0.1:6379/0
  - export CELERY_RESULT_BACKEND=redis://127.0.0.1:6379/0
  - celery -A rms_backend worker -l info

Project Structure
- manage.py – Django entrypoint
- rms_backend/ – settings, URLs, WSGI/ASGI, Celery
- apps (selected): accounts, core, menu, orders, coupons, payments, reservations, loyalty, billing, reports, engagement, integrations
- templates/ – minimal backend-only templates (no storefront)
- docs/ – notes (e.g., celery_setup.md)

Authentication
- JWT (primary): Powered by djangorestframework-simplejwt
  - Obtain tokens: POST /accounts/api/login/ with JSON body {"email" or "username", "password"}
  - Refresh token: POST /accounts/api/token/refresh/ with JSON {"refresh": "<token>"}
  - Verify token: POST /accounts/api/token/verify/ with JSON {"token": "<token>"}
  - Logout (server-side token blacklist if implemented): POST /accounts/api/logout/
- Session (optional/back-compat): DRF session auth available at /api/auth/ (login via admin or custom JSON session endpoints under /accounts/)
- Auth headers
  - Authorization: Bearer <access_token>
  - Content-Type: application/json

OpenAPI & Browsable Docs
- OpenAPI schema: GET /api/schema/
- Swagger UI: GET /api/docs/
- Redoc: GET /api/redoc/

Core API Prefixes
- Admin: /admin/
- Accounts (auth/profile): /accounts/api/
- Main APIs under /api/:
  - /api/core/…
  - /api/menu/…
  - /api/orders/…
  - /api/reservations/…
  - /api/coupons/…
  - /api/loyalty/…
  - /api/reports/…
  - /api/payments/…
  - /api/integrations/…

Key Endpoints (samples)
- Accounts
  - POST /accounts/api/login/ – returns {access, refresh}
    - curl -X POST http://localhost:8000/accounts/api/login/ \
      -H 'Content-Type: application/json' \
      -d '{"username":"admin","password":"pass"}'
  - POST /accounts/api/register/ – create user
  - POST /accounts/api/token/refresh/ – refresh JWT
  - GET  /accounts/api/profile/ – current profile (Bearer auth)
  - POST /accounts/api/change-password/
  - POST /accounts/api/password-reset/

- Menu (DefaultRouter under /api/menu/)
  - GET  /api/menu/categories/
  - GET  /api/menu/items/?search=…&ordering=…
  - GET  /api/menu/items/{id}/
  - GET  /api/menu/modifier-groups/
  - GET  /api/menu/modifiers/

- Orders (DefaultRouter under /api/orders/)
  - GET/POST /api/orders/carts/
  - GET/POST /api/orders/orders/
  - GET/POST /api/orders/order-items/
  - Webhooks: POST /api/orders/webhooks/ubereats/, /api/orders/webhooks/doordash/

- Reservations
  - GET/POST /api/reservations/reservations/
  - GET     /api/reservations/reservations/tables/

- Coupons
  - POST /coupons/validate/
  - POST /coupons/apply/
  - POST /coupons/apply-to-order/

- Payments
  - POST /api/payments/payment-intent/create/
  - GET  /api/payments/payment-intent/{id}/status/
  - POST /api/payments/payment-intent/{id}/cancel/
  - POST /api/payments/webhook/
  - GET  /api/payments/receipt/{order_id}/

- Reports, Loyalty, Integrations
  - See /api/docs/ for detailed schema and operations.

Request/Response Examples
- Auth login (JWT):
  - Request:
    - POST /accounts/api/login/
    - Body: {"username": "admin", "password": "pass"}
  - Response 200:
    - {"access": "<JWT>", "refresh": "<JWT>", "user": {…}}

- Get menu items:
  - curl -H 'Authorization: Bearer <token>' \
    http://localhost:8000/api/menu/items/?search=burger

- Create order from cart (example payload):
  - POST /api/orders/orders/
  - Body:
    {
      "location": 1,
      "items": [
        {"menu_item": 42, "quantity": 2, "modifiers": [3,4], "note": "no onions"}
      ],
      "tip_cents": 250,
      "coupon_code": "WELCOME10"
    }

Seeding Sample Data
- Scripts exist to quickly seed menu data:
  - python create_menu_items.py
  - python create_sample_modifiers.py
  - python populate_menu.py
- These expect migrations to be applied and may rely on demo images under media/.

CORS
- Configure allowed frontend origins via CORS_ALLOWED_ORIGINS in .env, e.g.:
  - CORS_ALLOWED_ORIGINS=http://localhost:3000,https://your-frontend.app

Deployment Notes
- Use Postgres in production. Configure PG_* environment variables.
- Static files via WhiteNoise; run collectstatic:
  - python manage.py collectstatic --noinput
- Suggested WSGI server: gunicorn
  - gunicorn rms_backend.wsgi:application --bind 0.0.0.0:8000 --workers 3
- HTTPS and security settings are enabled by default (SECURE_SSL_REDIRECT, HSTS). For local development set DEBUG=1 and override SSL flags in dev settings if needed.
- Celery workers for async tasks:
  - celery -A rms_backend worker -l info
  - celery -A rms_backend beat -l info  (if scheduled tasks are used)

Notes for Frontend Developers
- This backend exposes authenticated REST endpoints. Use JWT Bearer tokens in the Authorization header.
- Refer to /api/docs for the precise, live API schema of this environment.
- Storefront HTML pages and the React admin are intentionally removed; your app should render its own UI.
