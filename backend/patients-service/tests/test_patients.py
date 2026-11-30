from uuid import uuid4

from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from fastapi.testclient import TestClient

from medicore_common.tokens import issue_access


def headers(private: RSAPrivateKey, role: str, subject: str | None = None) -> dict[str, str]:
    token = issue_access(private, subject or str(uuid4()), role)
    return {"Authorization": f"Bearer {token}"}


def sample() -> dict[str, object]:
    return {
        "given_name": "Ana",
        "family_name": "López",
        "birth_date": "1990-04-02",
        "sex": "FEMALE",
        "phone": "55 1234 5678",
        "email": "ana.lopez@medicore.example",
        "address": "Calle Falsa 123",
    }


def test_recepcion_crea_y_medico_solo_lee(client: tuple[TestClient, object]) -> None:
    http, private = client
    created = http.post("/patients", json=sample(), headers=headers(private, "RECEPTIONIST"))
    assert created.status_code == 201
    body = created.json()
    assert body["code"] == "PAC-00001"
    assert body["phone"] == "5512345678"

    denied = http.post("/patients", json=sample(), headers=headers(private, "DOCTOR"))
    assert denied.status_code == 403

    found = http.get(f"/patients/{body['id']}", headers=headers(private, "DOCTOR"))
    assert found.status_code == 200


def test_busqueda_sin_acentos_y_estado(client: tuple[TestClient, object]) -> None:
    http, private = client
    staff = headers(private, "RECEPTIONIST")
    http.post("/patients", json=sample(), headers=staff)
    search = http.get("/patients/search", params={"q": "lopez"}, headers=staff)
    assert search.status_code == 200
    assert search.json()["total"] == 1
    patient_id = search.json()["items"][0]["id"]
    inactive = http.patch(
        f"/patients/{patient_id}/status",
        json={"status": "INACTIVE"},
        headers=staff,
    )
    assert inactive.status_code == 200
    listed = http.get("/patients", params={"status": "INACTIVE"}, headers=headers(private, "ADMIN"))
    assert listed.json()["total"] == 1


def test_interno_y_paginacion(client: tuple[TestClient, object]) -> None:
    http, private = client
    created = http.post("/patients", json=sample(), headers=headers(private, "ADMIN"))
    patient_id = created.json()["id"]
    hidden = http.get(f"/internal/patients/{patient_id}")
    assert hidden.status_code == 401
    visible = http.get(
        f"/internal/patients/{patient_id}",
        headers={"X-Internal-Token": "local-internal-token"},
    )
    assert visible.status_code == 200
    assert visible.json()["status"] == "ACTIVE"
    too_big = http.get("/patients", params={"page_size": 101}, headers=headers(private, "ADMIN"))
    assert too_big.status_code == 422
    future = sample()
    future["birth_date"] = "2999-01-01"
    invalid = http.post("/patients", json=future, headers=headers(private, "ADMIN"))
    assert invalid.status_code == 422
