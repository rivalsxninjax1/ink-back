from __future__ import annotations

import io
from decimal import Decimal

import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient


@pytest.fixture()
def api_client() -> APIClient:
    return APIClient()


@pytest.fixture()
def staff_user(db):
    User = get_user_model()
    return User.objects.create_user(username="staff", password="x", is_staff=True)


@pytest.fixture()
def normal_user(db):
    User = get_user_model()
    return User.objects.create_user(username="user", password="x")


@pytest.fixture()
def loyalty_setup(db, normal_user):
    from loyalty.models import LoyaltyRank, LoyaltyProfile

    rank = LoyaltyRank.objects.create(
        code="gold",
        name="Gold",
        tip_cents=500,
        is_active=True,
        sort_order=1,
        earn_points_per_currency=Decimal("1.00"),
        burn_cents_per_point=1,
    )
    profile = LoyaltyProfile.objects.create(user=normal_user, rank=rank, points=0)
    return {"rank": rank, "profile": profile}


@pytest.mark.django_db
def test_ranks_public_list_and_staff_create(api_client: APIClient, staff_user, normal_user):
    # Public can list
    resp = api_client.get("/api/loyalty/ranks/")
    assert resp.status_code == 200

    # Non-staff cannot create
    api_client.force_authenticate(user=normal_user)
    resp = api_client.post(
        "/api/loyalty/ranks/",
        {
            "code": "silver",
            "name": "Silver",
            "tip_cents": 100,
            "earn_points_per_currency": "1.00",
            "burn_cents_per_point": 1,
            "is_active": True,
            "sort_order": 2,
        },
        format="json",
    )
    assert resp.status_code in (401, 403)

    # Staff can create; validation prevents invalid values
    api_client.force_authenticate(user=staff_user)
    bad = api_client.post(
        "/api/loyalty/ranks/",
        {
            "code": "invalid",
            "name": "Invalid",
            "tip_cents": -1,
            "earn_points_per_currency": 0,  # invalid per serializer
            "burn_cents_per_point": 0,     # invalid per serializer
            "is_active": True,
            "sort_order": 99,
        },
        format="json",
    )
    assert bad.status_code == 400
    assert "tip_cents" in bad.data

    ok = api_client.post(
        "/api/loyalty/ranks/",
        {
            "code": "silver",
            "name": "Silver",
            "tip_cents": 100,
            "earn_points_per_currency": "1.25",
            "burn_cents_per_point": 1,
            "is_active": True,
            "sort_order": 2,
        },
        format="json",
    )
    assert ok.status_code == 201


@pytest.mark.django_db
def test_profiles_visibility_and_update(api_client: APIClient, loyalty_setup, staff_user, normal_user):
    from loyalty.models import LoyaltyProfile, LoyaltyRank

    # Anonymous blocked (401 or 403 depending on auth backends)
    resp = api_client.get("/api/loyalty/profiles/")
    assert resp.status_code in (401, 403)

    # Normal user sees only their profile
    api_client.force_authenticate(user=normal_user)
    resp = api_client.get("/api/loyalty/profiles/")
    assert resp.status_code == 200
    assert resp.data.get("count") == 1
    assert len(resp.data.get("results", [])) == 1
    prof_id = resp.data["results"][0]["id"]

    # Cannot create via API
    resp = api_client.post("/api/loyalty/profiles/", {"user": normal_user.id}, format="json")
    assert resp.status_code == 405

    # Can update notes, but cannot change rank_id as non-staff
    # First, attempt a valid rank change target
    other_rank = LoyaltyRank.objects.create(
        code="silver2",
        name="Silver 2",
        tip_cents=250,
        is_active=True,
        sort_order=5,
        earn_points_per_currency=Decimal("1.00"),
        burn_cents_per_point=1,
    )
    resp = api_client.patch(
        f"/api/loyalty/profiles/{prof_id}/",
        {"notes": "VIP", "rank_id": other_rank.id},
        format="json",
    )
    # rank_id attempt should trigger validation error
    assert resp.status_code == 400
    assert "rank_id" in resp.data
    assert "rank_id" in resp.data

    # Staff can change rank_id
    api_client.force_authenticate(user=staff_user)
    new_rank = LoyaltyRank.objects.create(
        code="platinum",
        name="Platinum",
        tip_cents=900,
        is_active=True,
        sort_order=0,
        earn_points_per_currency=Decimal("2.00"),
        burn_cents_per_point=1,
    )
    resp = api_client.patch(
        f"/api/loyalty/profiles/{prof_id}/",
        {"rank_id": new_rank.id},
        format="json",
    )
    assert resp.status_code == 200
    assert resp.data["rank"]["code"] == "platinum"


@pytest.mark.django_db
def test_profile_adjust_and_ledger(api_client: APIClient, loyalty_setup, staff_user, normal_user):
    from loyalty.models import LoyaltyPointsLedger

    profile = loyalty_setup["profile"]

    # Non-staff forbidden
    api_client.force_authenticate(user=normal_user)
    resp = api_client.post(
        f"/api/loyalty/profiles/{profile.id}/adjust/",
        {"delta": 10, "reason": "Manual test"},
        format="json",
    )
    assert resp.status_code == 403

    # Staff: missing fields validation
    api_client.force_authenticate(user=staff_user)
    resp = api_client.post(
        f"/api/loyalty/profiles/{profile.id}/adjust/",
        {"reason": "Missing delta"},
        format="json",
    )
    assert resp.status_code == 400
    resp = api_client.post(
        f"/api/loyalty/profiles/{profile.id}/adjust/",
        {"delta": 5},
        format="json",
    )
    assert resp.status_code == 400

    # Staff: valid adjust creates ledger and updates points
    before = profile.points
    resp = api_client.post(
        f"/api/loyalty/profiles/{profile.id}/adjust/",
        {"delta": 7, "reason": "Promo", "reference": "TEST-001"},
        format="json",
    )
    assert resp.status_code == 200
    profile.refresh_from_db()
    assert profile.points == before + 7
    assert LoyaltyPointsLedger.objects.filter(profile=profile, reason__icontains="Promo").exists()

    # Ledger action on profile
    resp = api_client.get(f"/api/loyalty/profiles/{profile.id}/ledger/")
    assert resp.status_code == 200
    assert isinstance(resp.data, list)
    assert any(entry["delta"] == 7 for entry in resp.data)


@pytest.mark.django_db
def test_ledger_list_and_filters(api_client: APIClient, loyalty_setup, staff_user, normal_user):
    # Create a few ledger entries
    from loyalty.models import LoyaltyPointsLedger

    profile = loyalty_setup["profile"]
    LoyaltyPointsLedger.objects.create(profile=profile, delta=3, type="EARN", reason="A").apply()
    LoyaltyPointsLedger.objects.create(profile=profile, delta=-1, type="BURN", reason="B").apply()

    # Anonymous blocked (401 or 403 depending on auth backends)
    resp = api_client.get("/api/loyalty/ledger/")
    assert resp.status_code in (401, 403)

    # Any authenticated user can list
    api_client.force_authenticate(user=normal_user)
    resp = api_client.get("/api/loyalty/ledger/")
    assert resp.status_code == 200
    assert resp.data.get("count", 0) >= 2
    assert len(resp.data.get("results", [])) >= 2

    # Filter by profile
    resp = api_client.get(f"/api/loyalty/ledger/?profile={profile.id}")
    assert resp.status_code == 200
    results = resp.data.get("results", [])
    assert all(entry["profile"] == profile.id for entry in results)


@pytest.mark.django_db
def test_export_csv_staff_only(api_client: APIClient, loyalty_setup, staff_user, normal_user):
    # Non-staff forbidden
    api_client.force_authenticate(user=normal_user)
    resp = api_client.get("/api/loyalty/profiles/export_csv/")
    assert resp.status_code == 403

    # Staff allowed and returns CSV
    api_client.force_authenticate(user=staff_user)
    resp = api_client.get("/api/loyalty/profiles/export_csv/")
    assert resp.status_code == 200
    assert "text/csv" in resp["Content-Type"]
    # Basic CSV structure check
    content = resp.content.decode()
    assert "user_id,user,rank,points" in content.splitlines()[0]


@pytest.mark.django_db
def test_preview_endpoint(api_client: APIClient, loyalty_setup, normal_user):
    # Requires auth (401 or 403 depending on auth backends)
    resp = api_client.post("/api/loyalty/preview/", {"subtotal": 50}, format="json")
    assert resp.status_code in (401, 403)

    api_client.force_authenticate(user=normal_user)
    # With rank tip_cents=500 => $5 off, capped by subtotal
    resp = api_client.post("/api/loyalty/preview/", {"subtotal": 3}, format="json")
    assert resp.status_code == 200
    assert resp.data["discount"] == "3.00"
    # Larger subtotal gets full $5.00
    resp = api_client.post("/api/loyalty/preview/", {"subtotal": 50}, format="json")
    assert resp.status_code == 200
    assert resp.data["discount"] == "5.00"
    assert "Gold" in (resp.data.get("message") or "")

    # If user had no rank/profile, discount would be 0.00 (simulate by unauthenticated earlier)
