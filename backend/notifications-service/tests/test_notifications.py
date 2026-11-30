from uuid import uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from fastapi.testclient import TestClient

from app.main import create_app
from app.settings import Settings
from medicore_common.tokens import generate_keypair, issue_access


@pytest.fixture
def client() -> tuple[TestClient, RSAPrivateKey, str]:
    private, public = generate_keypair()
    user_id = str(uuid4())
    application = create_app(Settings(public_key=public))
    return TestClient(application), private, user_id


def headers(private: RSAPrivateKey, user_id: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {issue_access(private, user_id, 'DOCTOR')}"}


def test_aviso_propio_idempotente_y_sin_texto_clinico(
    client: tuple[TestClient, RSAPrivateKey, str],
) -> None:
    http, private, user_id = client
    event_id = str(uuid4())
    payload = {
        "recipient_user_id": user_id,
        "event_id": event_id,
        "event_type": "appointment.created",
        "title": "Cita registrada",
        "body": "Hay una cita nueva en la agenda.",
    }
    internal = {"X-Internal-Token": "local-internal-token"}
    created = http.post("/internal/notifications", json=payload, headers=internal)
    assert created.status_code == 201
    repeated = http.post("/internal/notifications", json=payload, headers=internal)
    assert repeated.status_code == 200
    assert repeated.json()["id"] == created.json()["id"]

    clinical = dict(payload)
    clinical["event_id"] = str(uuid4())
    clinical["symptoms"] = ["no debe guardarse"]
    rejected = http.post("/internal/notifications", json=clinical, headers=internal)
    assert rejected.status_code == 422

    own = headers(private, user_id)
    listing = http.get("/notifications", headers=own)
    assert listing.status_code == 200
    assert listing.json()["total"] == 1
    notice_id = listing.json()["items"][0]["id"]
    other = http.get("/notifications", headers=headers(private, str(uuid4())))
    assert other.json()["total"] == 0
    hidden = http.get(f"/notifications/{notice_id}", headers=headers(private, str(uuid4())))
    assert hidden.status_code == 404
    read = http.patch(f"/notifications/{notice_id}/read", headers=own)
    assert read.status_code == 200
    assert read.json()["read_at"] is not None
