import pytest
from fastapi.testclient import TestClient

from aurora.api.app import create_app


@pytest.mark.smoke
def test_memory_health_slo_smoke():
    app = create_app()
    client = TestClient(app)
    r = client.get("/api/v1/memory/health")
    assert r.status_code == 200
    data = r.json()
    assert data["status"] in ("green", "yellow")
    assert "latency_recent" in data
