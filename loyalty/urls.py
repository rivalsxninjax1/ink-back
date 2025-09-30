"""Loyalty URLs.

If the historical 'loyality.urls' module exists, proxy to it (backward
compatibility). Otherwise, expose this app's DRF router from api_urls.
"""
from importlib import import_module

app_name = "loyalty"

try:
    legacy = import_module("loyality.urls")
    urlpatterns = getattr(legacy, "urlpatterns", [])
except Exception:
    # Fallback to our own API urls
    from .api_urls import urlpatterns as _api_urlpatterns

    urlpatterns = _api_urlpatterns
