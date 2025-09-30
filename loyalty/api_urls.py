from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .api_views import (
    LoyaltyProfileViewSet,
    LoyaltyRankViewSet,
    LoyaltyLedgerViewSet,
    LoyaltyPreviewView,
)

router = DefaultRouter()
# Preferred flat paths under /api/loyalty/
router.register(r'ranks', LoyaltyRankViewSet, basename='loyalty-rank')
router.register(r'profiles', LoyaltyProfileViewSet, basename='loyalty-profile')
router.register(r'ledger', LoyaltyLedgerViewSet, basename='loyalty-ledger')

# Backward-compatible legacy paths (double "loyalty/..."), keep temporarily
router.register(r'loyalty/ranks', LoyaltyRankViewSet, basename='loyalty-rank-legacy')
router.register(r'loyalty/profiles', LoyaltyProfileViewSet, basename='loyalty-profile-legacy')
router.register(r'loyalty/ledger', LoyaltyLedgerViewSet, basename='loyalty-ledger-legacy')

urlpatterns = [
    path('', include(router.urls)),
    # Preview endpoint (preferred)
    path('preview/', LoyaltyPreviewView.as_view(), name='loyalty-preview'),
    # Legacy preview path to avoid breaking old clients
    path('loyalty/preview/', LoyaltyPreviewView.as_view(), name='loyalty-preview-legacy'),
]
