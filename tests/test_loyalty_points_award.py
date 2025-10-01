from __future__ import annotations

from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from django.db import transaction


@pytest.mark.django_db
def test_loyalty_points_awarded_on_task_run():
    from loyalty.models import LoyaltyRank, LoyaltyProfile, LoyaltyPointsLedger
    from orders.models import Order
    from payments.tasks import process_loyalty_rewards_task

    User = get_user_model()
    user = User.objects.create_user(username="loyal_test_user", password="x")

    rank = LoyaltyRank.objects.create(
        code="gold", name="Gold", tip_cents=500, is_active=True,
        sort_order=1, earn_points_per_currency=Decimal("1.50"), burn_cents_per_point=1,
    )
    LoyaltyProfile.objects.create(user=user, rank=rank, points=0)

    # Create a minimal Order; adapt fields if your Order model differs
    order = Order.objects.create(user=user, total_amount=Decimal("50.00"))

    # Run the task
    process_loyalty_rewards_task(order.id)

    prof = LoyaltyProfile.objects.get(user=user)
    # Expect floor(50.00 * 1.50) = 75
    assert prof.points >= 75

    # There should be an EARN ledger entry
    entries = list(LoyaltyPointsLedger.objects.filter(profile=prof, type="EARN"))
    assert any(e.delta >= 75 for e in entries)
