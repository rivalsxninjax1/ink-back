# API Documentation for Frontend Developers

This backend is API-only. It exposes authenticated REST endpoints for your frontend (web/mobile). This document gives you everything you need to consume the API without opening any other files.

Base URLs
- Root docs: GET `/` → Swagger UI (try-it-out enabled)
- Health check: GET `/health/` → `{ status: "healthy" | "unhealthy", ... }`
- API base: `/api/`
- Accounts base: `/accounts/api/`

OpenAPI & Tools
- Schema: GET `/api/schema/`
- Swagger: GET `/api/docs/` (also at `/`)
- Redoc: GET `/api/redoc/`
- Tip: Import the OpenAPI schema URL into Postman/Insomnia to browse endpoints and generate clients.

Authentication
- Primary: JWT (djangorestframework-simplejwt)
  - Header: `Authorization: Bearer <access_token>`
  - Obtain: POST `/accounts/api/login/` with `{ "username" or "email", "password" }`
  - Refresh: POST `/accounts/api/token/refresh/` with `{ "refresh": "<token>" }`
  - Verify: POST `/accounts/api/token/verify/` with `{ "token": "<access or refresh>" }`
  - Logout: POST `/accounts/api/logout/` (server-side invalidation if configured)
- Optional: Session (cookie) endpoints remain for legacy flows
  - Browsable login at `/api/auth/` (dev/testing)
  - JSON session endpoints live under `/accounts/` (see “Accounts”)

Conventions
- Content-Type: `application/json` for requests and responses.
- Pagination: PageNumber (`?page=1&?page_size=20`, max 100 unless stated).
- Filtering: DRF conventions using query params (e.g., `?search=burger&ordering=name`).
- Time: ISO 8601 datetimes in UTC unless noted.
- Errors: One of `{ "detail": "..." }` or `{ "error": "..." }` plus field-specific messages when validation fails.

Rate Limiting
- 429 Too Many Requests responses include `{ "error": "Rate Limit Exceeded", "message": "..." }`.
- Sensitive endpoints (login, register, password reset) have stricter limits; general user caps are generous.

Cross-Origin (CORS)
- Allowed origins are configured server-side. For local dev: `http://localhost:3000` is typical.
- Send credentials only if you are using session auth. JWT flows don’t require `credentials: include`.

Entities Overview
- Accounts: authenticate, manage profile, change password, reset password
- Menu: categories, items, modifier-groups, modifiers
- Orders: carts (guest/session or user), orders, order-items, analytics
- Payments: Stripe payment intents + simple success/cancel pages for redirects
- Coupons: validate/apply to cart
- Reservations: tables + reservations
- Reports: analytics/audit (admin/staff)
- Integrations: platform webhooks + sync (admin/staff)
- WebSockets: realtime order, reservation, and reporting updates

Accounts
- Base: `/accounts/api/`
- Endpoints
  - POST `/login/` → `{ access, refresh, user }`
  - POST `/register/` → `{ user, access, refresh }`
  - POST `/logout/` → `{ ok: true }`
  - POST `/token/refresh/` → `{ access }`
  - POST `/token/verify/` → `{}` (200 on success)
  - POST `/token/session/` → exchange current session for JWT
  - GET `/profile/` → current user; PUT to update
  - POST `/change-password/` → `{ old_password, new_password }`
  - POST `/password-reset/` → `{ email }`
  - POST `/password-reset/confirm/` → `{ uid, token, new_password }`
- Example: login
  - curl -X POST http://localhost:8000/accounts/api/login/ \
    -H 'Content-Type: application/json' \
    -d '{"username":"admin","password":"pass"}'

Menu
- Base: `/api/menu/`
- Endpoints
  - GET `/categories/` → list categories (search/order supported)
  - GET `/categories/{id}/`
  - GET `/categories/{id}/items/`
  - GET `/items/` → filters: `search`, `category_id`, dietary flags, `min_price`, `max_price`
  - GET `/items/{id}/`
  - GET `/modifier-groups/`, GET `/modifiers/`
- Example: search items
  - curl -H 'Authorization: Bearer <token>' \
    'http://localhost:8000/api/menu/items/?search=burger&ordering=name'
- Example response (item)
  - {
    "id": 42,
    "name": "Classic Burger",
    "description": "…",
    "price": "12.50",
    "category": {"id": 3, "name": "Burgers"},
    "modifier_groups": [ {"id": 10, "name": "Extras", …} ]
  }

Orders (Carts, Orders, Items)
- Base: `/api/orders/`
- ViewSets (DefaultRouter)
  - `/carts/` — get/create current cart; guest carts use session; users use account
  - `/orders/` — create and manage orders
  - `/order-items/` — view items within orders
- Cart actions (under `/carts/`)
  - GET `/` → current cart (auto-creates if missing)
  - POST `/add_item/` → `{ menu_item_id, quantity, selected_modifiers?, notes? }`
  - PATCH `/update_item/` → `{ cart_item_id, quantity?, notes? }`
  - DELETE `/remove_item/` → `{ cart_item_id }`
  - DELETE `/clear/`
  - GET `/summary/` → quick totals
  - GET `/modifiers/?menu_item=<id>` → modifiers for an item
  - POST `/assign_table/` → `{ table_id?, delivery_option? }`
  - POST `/apply_coupon/` → `{ coupon_code }`; POST `/remove_coupon/`
  - POST `/set_tip/` → `{ tip_amount }` or `{ tip_percentage }`
  - GET `/analytics/` → cart-level analytics
- Orders
  - GET `/orders/` → list (user/session scoped)
  - POST `/orders/` → create order from active cart
  - GET `/orders/{id}/`, GET `/orders/{id}/track/`
  - GET `/orders/recent/`
  - POST `/orders/{id}/cancel/`
  - POST `/orders/{id}/refund/` → `{ refund_amount, reason? }`
  - PATCH `/orders/{id}/update_status/` (staff)
- Order Items
  - GET `/order-items/?order__status=…` (filters)
  - PATCH `/order-items/{id}/update_status/`
  - GET `/order-items/by_order/?order_id=…`
- Example: add to cart
  - curl -X POST http://localhost:8000/api/orders/carts/add_item/ \
    -H 'Content-Type: application/json' \
    -d '{"menu_item_id":42,"quantity":2,"selected_modifiers":[{"modifier_id":7,"quantity":1}]}'
- Example: create order
  - curl -X POST http://localhost:8000/api/orders/orders/ -H 'Authorization: Bearer <token>' -H 'Content-Type: application/json' -d '{}'

Payments (Stripe)
- Base: `/api/payments/`
- Endpoints
  - POST `/payment-intent/create/` → `{ amount_cents, currency?, order_id?, metadata? }`
  - GET `/payment-intent/{payment_intent_id}/status/`
  - POST `/payment-intent/{payment_intent_id}/cancel/`
  - POST `/webhook/` (server-to-server; Stripe)
  - GET `/receipt/{order_id}/` → PDF
- Typical client flow
  1) Create intent (server): POST `/payment-intent/create/` → `{ client_secret, … }`
  2) Confirm on client with Stripe.js using the `client_secret`
  3) Optionally poll status or rely on webhook
- Example: create intent
  - curl -X POST http://localhost:8000/api/payments/payment-intent/create/ \
    -H 'Authorization: Bearer <token>' -H 'Content-Type: application/json' \
    -d '{"amount_cents": 1599, "currency": "usd", "order_id": 123}'

Coupons
- Two styles are available:
  - Server actions on cart (recommended): `/carts/apply_coupon/`, `/carts/remove_coupon/`
  - Legacy endpoints:
    - POST `/coupons/validate/` → `{ code }`
    - POST `/coupons/apply/` → session-based
    - POST `/coupons/apply-to-order/` → apply to an existing order
- API ViewSet: `/api/coupons/coupons/` supports CRUD for admin/staff

Reservations
- Base: `/api/reservations/`
- Endpoints
  - `/reservations/tables/` — list tables, availability filters
  - `/reservations/` — CRUD reservations; custom actions include `confirm`, `cancel`, `check_in`, `walkin`
- Example: list tables
  - curl http://localhost:8000/api/reservations/reservations/tables/

Core (Org/Location/Service Types)
- Base: `/api/core/`
- Endpoints (read-only)
  - `/organizations/`
  - `/locations/` and `/locations/{id}/`
  - `/service-types/` and availability checks
  - `/tables/` and availability checks

Reports (Admin/Staff)
- Base: `/api/reports/`
- Endpoints
  - `/reports/daily-sales/`
  - `/reports/shifts/`
  - `/analytics/orders/`, `/analytics/menu/`
  - `/audit-logs/`

Integrations (Admin)
- Base: `/api/integrations/`
- Endpoints
  - Webhooks: `/ubereats/webhook/`, `/doordash/webhook/`
  - Back-office: `/menu/sync/`, `/inventory/availability/`, `/orders/recent/`, `/reports/sales/`, `/order/status/`

WebSockets
- ASGI paths
  - `ws://<host>/ws/orders/`
  - `ws://<host>/ws/reservations/`
  - `ws://<host>/ws/reports/`
- Auth: session or JWT via cookie/header depending on client; use a channels-compatible auth approach.

Error Handling (Examples)
- 400 validation
  - { "error": "Invalid cart ID" } or field map `{ "quantity": ["Must be >= 1"] }`
- 401 unauthorized
  - { "detail": "Authentication credentials were not provided." }
- 403 forbidden
  - { "error": "Forbidden" }
- 404 not found
  - { "error": "Not Found" }
- 429 rate limited
  - { "error": "Rate Limit Exceeded", "message": "Too many requests. Please slow down." }

Security Tips for Frontend
- Store JWT access tokens in memory when possible; refresh tokens in secure storage or via a backend-for-frontend.
- Send Authorization header only to your API origin.
- Prefer server-side coupon application via `/carts/apply_coupon/` to keep pricing authoritative.
- Avoid trusting client-side totals; backend is the source of truth.

Environment Checklist for Frontend
- Configure base API URL per environment.
- Ensure your frontend origin is whitelisted by CORS.
- Payments: use the Stripe publishable key in frontend; secret keys stay server-side.

Copy/Paste Setup (Local dev)
- Obtain a token
  - ACCESS=$(curl -s -X POST http://localhost:8000/accounts/api/login/ \
      -H 'Content-Type: application/json' \
      -d '{"username":"admin","password":"pass"}' | jq -r .access)
- Call an endpoint
  - curl -H "Authorization: Bearer $ACCESS" http://localhost:8000/api/menu/items/

That’s it. For any unlisted detail, the live Swagger at `/api/docs/` reflects the exact state of routes and serializers in this environment.

Loyalty
- Base: `/api/loyalty/`
- Endpoints
  - GET `/ranks/` → public list of ranks; staff can POST/PUT/PATCH
  - GET `/profiles/` → user sees only their profile; staff see all
  - POST `/profiles/{id}/adjust/` (staff) → `{ delta, reason, reference? }`
  - GET `/profiles/{id}/ledger/` → last entries (max 200)
  - GET `/ledger/` → read-only ledger (staff and users for their entries)
  - POST `/preview/` (auth) → `{ subtotal }` → `{ discount, message }`
- Notes
  - Profile creation via API is disabled; profiles are system-managed.
  - Users cannot change `points` or `rank`; only staff can adjust or assign rank.
  - Legacy paths under `/api/loyalty/loyalty/*` continue to work for backward compatibility.
- Examples
  - curl -H 'Authorization: Bearer <token>' http://localhost:8000/api/loyalty/profiles/
  - curl -X POST -H 'Authorization: Bearer <token>' -H 'Content-Type: application/json' \
        -d '{"subtotal": 49.99}' http://localhost:8000/api/loyalty/preview/
