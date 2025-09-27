# rms_backend/urls.py
from __future__ import annotations

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path, re_path
from drf_spectacular.views import SpectacularAPIView, SpectacularSwaggerView, SpectacularRedocView
from core.views import (
    favicon, apple_touch_icon, apple_touch_icon_precomposed, health_check,
)
urlpatterns = [
    # Favicon / Touch icons to prevent 404 noise
    path("favicon.ico", favicon, name="favicon"),
    path("apple-touch-icon.png", apple_touch_icon, name="apple_touch_icon"),
    path("apple-touch-icon-precomposed.png", apple_touch_icon_precomposed, name="apple_touch_icon_precomposed"),
    # Healthcheck and root docs redirect
    path("health/", health_check, name="health"),
    path("", SpectacularSwaggerView.as_view(url_name="schema"), name="root_docs"),

    # Auth endpoints (DRF browsable login only); session JSON routes are under accounts/
    path("api/auth/", include("rest_framework.urls")),
    
    # Django default admin interface
    path("admin/", admin.site.urls),
    
    # No embedded React Admin; API-only backend

    # API Documentation
    path("api/schema/", SpectacularAPIView.as_view(), name="schema"),
    path("api/docs/", SpectacularSwaggerView.as_view(url_name="schema"), name="swagger-ui"),
    path("api/redoc/", SpectacularRedocView.as_view(url_name="schema"), name="redoc"),

    # Accounts (session JSON for modal; also JWT optional endpoints are inside)
    # FIX: use the "accounts" namespace to match includes elsewhere in the project
    path("accounts/", include(("accounts.urls", "accounts"), namespace="accounts")),

    # Coupons (kept on its own prefix to preserve existing links)
    path("coupons/", include(("coupons.urls", "coupons"), namespace="coupons")),

    # (shop/ mount removed; storefront now at root)

    # Payments (Stripe checkout + webhook)
    path("payments/", include(("payments.urls", "payments"), namespace="payments")),
    # Reservation REST API only (no portal UI)

    # ---- Comprehensive REST APIs ----
    # New comprehensive DRF APIs with full CRUD operations
    path("api/", include(("core.api_urls", "core_api"), namespace="core_api")),
    path("api/menu/", include(("menu.api_urls", "menu_api"), namespace="menu_api")),
    path("api/orders/", include(("orders.api_urls", "orders_api"), namespace="orders_api")),
    path("api/reports/", include(("reports.urls", "reports"), namespace="reports")),
    path("api/reservations/", include(("reservations.urls", "reservations"), namespace="reservations")),
    path("api/coupons/", include(("coupons.api_urls", "coupons_api"), namespace="coupons_api")),
    path("api/loyalty/", include(("loyalty.api_urls", "loyalty_api"), namespace="loyalty_api")),
    path("api/payments/", include(("payments.urls", "payments_api"), namespace="payments_api")),
    path("api/integrations/", include(("integrations.urls", "integrations"), namespace="integrations")),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)

# Error handlers (served by storefront)
# Error handlers (storefront is React app, not Django app)
# handler400 = "storefront.views.http_400"
# handler403 = "storefront.views.http_403"
# handler404 = "storefront.views.http_404"
# handler500 = "storefront.views.http_500"
