from django.urls import path, include
from rest_framework.routers import DefaultRouter

from .api_views import (
    LoyaltyProfileViewSet,
    LoyaltyRankViewSet,
    LoyaltyLedgerViewSet,
    LoyaltyPreviewView,
)

router = DefaultRouter()
# Flat paths under /api/loyalty/
router.register(r'ranks', LoyaltyRankViewSet, basename='loyalty-rank')
router.register(r'profiles', LoyaltyProfileViewSet, basename='loyalty-profile')
router.register(r'ledger', LoyaltyLedgerViewSet, basename='loyalty-ledger')

urlpatterns = [
    path('', include(router.urls)),
    # Preview endpoint
    path('preview/', LoyaltyPreviewView.as_view(), name='loyalty-preview'),
]
