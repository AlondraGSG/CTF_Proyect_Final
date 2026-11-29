from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_live_responde_ok() -> None:
    response = client.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "medical-records-service"}


def test_ready_indica_base_no_configurada() -> None:
    response = client.get("/health/ready")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["database"] == "not_configured"
