from uuid import UUID, uuid4

import pytest
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from fastapi.testclient import TestClient

from app.domain import RecordStore
from app.main import create_app
from app.settings import Settings
from medicore_common.tokens import generate_keypair, issue_access

NOTE = "Nota ficticia de demostración. Sin valor clínico."


class StaticDirectory:
    def require_active_doctor(self, doctor_id: UUID) -> str:
        return "Elena Ríos"

    def require_active_patient(self, patient_id: UUID) -> tuple[str, str]:
        return "PAC-00001", "Ana López"


@pytest.fixture
def world() -> tuple[TestClient, UUID, UUID, RSAPrivateKey]:
    private, public = generate_keypair()
    application = create_app(Settings(public_key=public))
    application.state.store = RecordStore(StaticDirectory())  # type: ignore[arg-type]
    return TestClient(application), uuid4(), uuid4(), private


def headers(private: RSAPrivateKey, role: str, subject: UUID) -> dict[str, str]:
    return {"Authorization": f"Bearer {issue_access(private, str(subject), role)}"}


def test_expediente_segun_rol(world: tuple[TestClient, UUID, UUID, RSAPrivateKey]) -> None:
    http, doctor_id, patient_id, private = world
    doctor = headers(private, "DOCTOR", doctor_id)
    created = http.post("/medical-records", json={"patient_id": str(patient_id)}, headers=doctor)
    assert created.status_code == 201
    record_id = created.json()["id"]
    entry = http.post(
        f"/medical-records/{record_id}/entries",
        json={"note": NOTE, "symptoms": ["tos ficticia"], "diagnoses": ["cuadro ficticio"]},
        headers=doctor,
    )
    assert entry.status_code == 201

    admin = headers(private, "ADMIN", uuid4())
    listing = http.get("/medical-records", headers=admin)
    assert listing.status_code == 200
    assert NOTE not in listing.text
    detail = http.get(f"/medical-records/{record_id}", headers=admin)
    assert detail.status_code == 200
    assert "note" not in detail.json()
    forbidden = http.get(f"/medical-records/{record_id}/entries", headers=admin)
    assert forbidden.status_code == 403

    reception = headers(private, "RECEPTIONIST", uuid4())
    assert http.get("/medical-records", headers=reception).status_code == 403

    other = uuid4()
    hidden = http.get(
        f"/medical-records/{record_id}/entries",
        headers=headers(private, "DOCTOR", other),
    )
    assert hidden.status_code == 404
    granted = http.post(
        f"/medical-records/{record_id}/access",
        json={"doctor_id": str(other), "level": "READ"},
        headers=doctor,
    )
    assert granted.status_code == 200
    visible = http.get(
        f"/medical-records/{record_id}/entries",
        headers=headers(private, "DOCTOR", other),
    )
    assert visible.status_code == 200
    assert visible.json()["items"][0]["note"] == NOTE
    audit = http.app.state.store.audit
    assert any(item.action == "read_entries" for item in audit)
    assert all(NOTE not in item.resource and NOTE not in item.action for item in audit)
    cannot_write = http.post(
        f"/medical-records/{record_id}/entries",
        json={"note": "Intento de otro médico", "symptoms": [], "diagnoses": []},
        headers=headers(private, "DOCTOR", other),
    )
    assert cannot_write.status_code == 404


def test_proyeccion_de_cita_queda_pendiente_y_se_aplica(
    world: tuple[TestClient, UUID, UUID, RSAPrivateKey],
) -> None:
    http, doctor_id, patient_id, private = world
    other = uuid4()
    pending = http.post(
        "/internal/record-access",
        json={
            "patient_id": str(patient_id),
            "doctor_id": str(other),
            "appointment_id": str(uuid4()),
        },
        headers={"X-Internal-Token": "local-internal-token"},
    )
    assert pending.status_code == 200
    assert pending.json()["status"] == "pending"
    created = http.post(
        "/medical-records",
        json={"patient_id": str(patient_id)},
        headers=headers(private, "DOCTOR", doctor_id),
    )
    record_id = created.json()["id"]
    entries = http.get(
        f"/medical-records/{record_id}/entries",
        headers=headers(private, "DOCTOR", other),
    )
    assert entries.status_code == 200
