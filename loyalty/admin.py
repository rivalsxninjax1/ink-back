"""Admin registrations for the loyalty app.

Attempts to re-export legacy admin from the historical 'loyality' module if
it's installed. If not, safely registers minimal ModelAdmins for the local
models so admin loads without errors.
"""

from __future__ import annotations

try:  # Prefer legacy admin if available (keeps any customizations)
    from loyality.admin import *  # type: ignore  # noqa: F401,F403
except Exception:
    # Safe fallback: register basic admins for our models
    from django.contrib import admin
    from .models import LoyaltyRank, LoyaltyProfile, LoyaltyPointsLedger

    @admin.register(LoyaltyRank)
    class LoyaltyRankAdmin(admin.ModelAdmin):
        list_display = ("code", "name", "tip_cents", "is_active", "sort_order")
        list_filter = ("is_active",)
        search_fields = ("code", "name")
        ordering = ("sort_order", "name")

    @admin.register(LoyaltyProfile)
    class LoyaltyProfileAdmin(admin.ModelAdmin):
        list_display = ("user", "rank", "points")
        list_select_related = ("user", "rank")
        search_fields = ("user__username", "user__email")
        list_filter = ("rank",)
        ordering = ("-points",)

    @admin.register(LoyaltyPointsLedger)
    class LoyaltyPointsLedgerAdmin(admin.ModelAdmin):
        list_display = ("profile", "delta", "type", "reason", "reference", "created_by", "created_at")
        list_select_related = ("profile", "created_by", "profile__user")
        list_filter = ("type", "created_at")
        search_fields = ("reason", "reference", "profile__user__username")
        date_hierarchy = "created_at"
