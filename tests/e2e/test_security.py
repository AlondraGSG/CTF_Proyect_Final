"""Seguridad por el gateway. Se omite si MEDICORE_E2E no vale 1."""

import os
import subprocess
from uuid import uuid4

import httpx
import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("MEDICORE_E2E") != "1",
    reason="Requiere el gateway en 127.0.0.1:8080",
)

GATEWAY = os.environ.get("MEDICORE_GATEWAY", "http://127.0.0.1:8080")
DOCKER = os.environ.get(
    "MEDICORE_DOCKER",
    r"C:\Program Files\Docker\Docker\resources\bin\docker.exe",
)
NOTE = "Nota-fase8-que-no-debe-aparecer-en-logs"


def login(client: httpx.Client, email: str, password: str) -> str:
    response = client.post("/api/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return str(response.json()["access_token"])


def test_cambio_de_rol_corta_el_access_y_el_log_no_lleva_la_nota() -> None:
    email = f"fase8.{uuid4().hex[:8]}@gmail.com"
    password = "Medicore-Fase8-Demo-2026"
    with httpx.Client(base_url=GATEWAY, timeout=20.0) as client:
        assert client.get("/internal/public-key").status_code == 404
        admin = login(client, "admin@medicore.example", "Medicore-Admin-Demo-2026")
        doctor = login(client, "elena.rios@medicore.example", "Medicore-Doctor-Demo-2026")
        doctor_id = client.get("/api/auth/me", headers={"Authorization": f"Bearer {doctor}"}).json()["id"]
        created = client.post(
            "/api/auth/register",
            headers={"Authorization": f"Bearer {admin}"},
            json={
                "email": email,
                "password": password,
                "full_name": "Cuenta Fase 8",
                "role": "RECEPTIONIST",
            },
        )
        assert created.status_code == 201, created.text
        user_id = created.json()["id"]
        reception = login(client, email, password)
        listed = client.get("/api/patients", headers={"Authorization": f"Bearer {reception}"})
        assert listed.status_code == 200, listed.text
        changed = client.patch(
            f"/api/users/{user_id}/role",
            headers={"Authorization": f"Bearer {admin}"},
            json={
                "role": "DOCTOR",
                "specialty": "Medicina familiar",
                "license_number": "MED-DEMO-FASE8",
            },
        )
        assert changed.status_code == 200, changed.text
        stale = client.get("/api/patients", headers={"Authorization": f"Bearer {reception}"})
        assert stale.status_code == 401, stale.text
        patient = client.post(
            "/api/patients",
            headers={"Authorization": f"Bearer {admin}"},
            json={
                "given_name": "Iris",
                "family_name": "Fase",
                "birth_date": "1991-04-04",
                "sex": "FEMALE",
                "phone": "5512340008",
                "email": f"iris.{uuid4().hex[:8]}@medicore.example",
                "address": "Calle Fase 8",
            },
        )
        assert patient.status_code == 201, patient.text
        opened = client.post(
            "/api/medical-records",
            headers={"Authorization": f"Bearer {doctor}"},
            json={"patient_id": patient.json()["id"]},
        )
        assert opened.status_code == 201, opened.text
        entry = client.post(
            f"/api/medical-records/{opened.json()['id']}/entries",
            headers={"Authorization": f"Bearer {doctor}"},
            json={"note": NOTE, "symptoms": ["tos ficticia"], "diagnoses": ["cuadro ficticio"]},
        )
        assert entry.status_code == 201, entry.text
        hidden = client.get(
            f"/api/medical-records/{opened.json()['id']}/entries",
            headers={"Authorization": f"Bearer {admin}"},
        )
        assert hidden.status_code == 403

    logs = []
    for name in ("medicore-records-1", "medicore-auth-1"):
        result = subprocess.run(
            [DOCKER, "logs", name],
            check=False,
            capture_output=True,
            text=True,
        )
        logs.append(result.stdout)
        logs.append(result.stderr)
    combined = "\n".join(logs)
    assert NOTE not in combined
    assert password not in combined
    assert doctor_id
