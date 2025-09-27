from __future__ import annotations

# Try to re-export from the historical 'loyality' app when available
try:  # pragma: no cover
    from loyality.services import *  # type: ignore  # noqa: F401,F403
except Exception:  # pragma: no cover
    # Safe fallbacks to ensure backend runs without the legacy package.
    from decimal import Decimal
    from typing import Tuple, Optional

    def eligible_discount_for_user(user, subtotal: Decimal | int | float = 0) -> Tuple[Decimal, Optional[str]]:
        """Return (discount_amount, message). Default: no discount.
        Provided for compatibility when legacy loyality package is absent.
        """
        try:
            _ = Decimal(str(subtotal or 0))
        except Exception:
            _ = Decimal("0.00")
        return Decimal("0.00"), None

    def get_available_reward_for_user(user):  # noqa: D401
        """Return an available reward for the user, or None (fallback)."""
        return None

    def reserve_reward_for_order(reward, order):  # noqa: D401
        """No-op fallback when legacy system is unavailable."""
        return None
