from __future__ import annotations

"""Loyalty service helpers.

Prefer the historical 'loyality' implementation when available. If not,
provide a solid built-in implementation that uses this app's models.
"""

# Try to re-export from the historical 'loyality' app when available
try:  # pragma: no cover
    from loyality.services import *  # type: ignore  # noqa: F401,F403
except Exception:  # pragma: no cover
    # Built-in implementation
    from __future__ import annotations

    from dataclasses import dataclass
    from decimal import Decimal
    from typing import Tuple, Optional

    from django.utils.functional import cached_property

    from .models import LoyaltyProfile

    def _q2(x) -> Decimal:
        try:
            return Decimal(str(x or 0)).quantize(Decimal("0.01"))
        except Exception:
            return Decimal("0.00")

    @dataclass(frozen=True)
    class FixedAmountReward:
        """Simple fixed-amount reward derived from user's loyalty rank.

        amount_cents: integer cents of discount to apply (e.g., 500 => $5.00)
        label: optional descriptor to show to the user
        """

        amount_cents: int
        label: str | None = None

        @cached_property
        def amount(self) -> Decimal:
            return _q2(Decimal(self.amount_cents) / Decimal(100))

        def as_discount_amount(self, subtotal: Decimal | int | float = 0) -> Decimal:
            sub = _q2(subtotal)
            # Do not exceed subtotal; clamp to >= 0.00
            return min(self.amount, sub) if sub > 0 else _q2(0)

    def _profile_for(user) -> Optional[LoyaltyProfile]:
        if not user or not getattr(user, "is_authenticated", False):
            return None
        return LoyaltyProfile.objects.select_related("rank").filter(user=user).first()

    def eligible_discount_for_user(user, subtotal: Decimal | int | float = 0) -> Tuple[Decimal, Optional[str]]:
        """Return (discount_amount, message) for a user based on loyalty rank.

        Rule: If the user has an active rank with a positive `tip_cents`,
        offer a fixed currency discount equal to that amount, capped at the
        provided subtotal. Otherwise, no discount.
        """
        p = _profile_for(user)
        if not p or not p.rank or not p.rank.is_active:
            return _q2(0), None
        tip_cents = int(getattr(p.rank, "tip_cents", 0) or 0)
        if tip_cents <= 0:
            return _q2(0), None
        reward = FixedAmountReward(amount_cents=tip_cents, label=getattr(p.rank, "name", None))
        amount = reward.as_discount_amount(_q2(subtotal))
        message = f"{p.rank.name} loyalty — {amount} off"
        return amount, message

    def get_available_reward_for_user(user):  # noqa: D401
        """Return an available reward object for checkout flows, or None."""
        p = _profile_for(user)
        if not p or not p.rank or not p.rank.is_active:
            return None
        tip_cents = int(getattr(p.rank, "tip_cents", 0) or 0)
        if tip_cents <= 0:
            return None
        return FixedAmountReward(amount_cents=tip_cents, label=getattr(p.rank, "name", None))

    def reserve_reward_for_order(reward, order):  # noqa: D401
        """No-op placeholder — fixed amount rewards don't need reservation.

        Provided for compatibility with checkout flow hooks.
        """
        return None
