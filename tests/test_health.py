import json
import pytest
from django.urls import reverse


@pytest.mark.django_db
def test_health_endpoint(client):
    url = reverse("health")
    resp = client.get(url)
    assert resp.status_code in (200, 503)
    data = json.loads(resp.content.decode())
    assert "status" in data
    assert "services" in data
    # In dev without Redis running, broker may be not_configured; database should at least report
    assert "database" in data["services"]
