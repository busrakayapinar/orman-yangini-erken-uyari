"""Saglik kontrolu endpoint dogrulama testleri."""

import sys
from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_endpoint_returns_ok() -> None:
    """GET /api/v1/health HTTP 200 ve beklenen alanlari dondurmelidir."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200

    payload = response.json()
    assert payload["status"] == "ok"
    assert isinstance(payload["service"], str) and len(payload["service"]) > 0
    assert payload["version"] == "0.1.0"
    assert payload["environment"] == "development"
    assert payload["ai_modes"]["vision"] == "lightweight"
    assert payload["ai_modes"]["xai"] == "shap_fast"

    # ISO-8601 zaman damgasi dogrulamasi
    parsed_ts = datetime.fromisoformat(payload["timestamp"])
    assert parsed_ts.tzinfo is not None
