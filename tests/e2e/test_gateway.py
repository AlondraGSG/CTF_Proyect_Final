"""Recorrido real por Nginx, Postgres y RabbitMQ. Se omite si MEDICARE_E2E no vale 1."""

import os
import time
from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import httpx
import psycopg
import pytest

pytestmark = pytest.mark.skipif(
    os.environ.get("MEDICORE_E2E") != "1",
    reason="Requiere el gateway en 127.0.0.1:8080 y las bases locales",
)

GATEWAY = os.environ.get("MEDICORE_GATEWAY", "http://127.0.0.1:8080")
TLS = os.environ.get("MEDICORE_GATEWAY_TLS", "https://127.0.0.1:8443")


def login(client: httpx.Client, email: str, password: str) -> str:
    response = client.post(
        "/api/auth/login",
        data={"username": email, "password": password},
    )
    assert response.status_code == 200, response.text
    return str(response.json()["access_token"])


def auth(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def wait_until(predicate, timeout: float = 25) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.5)
    raise AssertionError("La condición no se cumplió a tiempo.")


def test_flujos_por_el_gateway() -> None:
    with httpx.Client(base_url=GATEWAY, timeout=20.0) as client:
        page = client.get("/")
        assert page.status_code == 200
        assert "MediCore" in page.text
        assert client.get("/internal/public-key").status_code == 404
        assert client.get("/api/internal/public-key").status_code == 404

        admin = login(client, "admin@medicore.example", "Medicore-Admin-Demo-2026")
        doctor = login(client, "elena.rios@medicore.example", "Medicore-Doctor-Demo-2026")
        doctor_id = client.get("/api/auth/me", headers=auth(doctor)).json()["id"]
        reception = login(client, "recepcion@medicore.example", "Medicore-Reception-Demo-2026")
        email = f"e2e.{uuid4().hex[:8]}@medicore.example"
        created = client.post(
            "/api/patients",
            json={
                "given_name": "Nora",
                "family_name": "Campos",
                "birth_date": "1992-03-11",
                "sex": "FEMALE",
                "phone": "5587654321",
                "email": email,
                "address": "Avenida Demo 45",
            },
            headers=auth(reception),
        )
        assert created.status_code == 201, created.text
        patient_id = created.json()["id"]
        free = client.get(
            "/api/appointments/availability",
            params={"doctor_id": doctor_id, "on": "2027-01-04T08:00:00-06:00"},
            headers=auth(reception),
        )
        assert free.status_code == 200, free.text
        slot = free.json()["slots"][0]
        cited = client.post(
            "/api/appointments",
            json={
                "patient_id": patient_id,
                "doctor_id": doctor_id,
                "starts_at": slot,
                "reason": "Control administrativo",
            },
            headers=auth(reception),
        )
        assert cited.status_code == 201, cited.text
        confirmed = client.patch(
            f"/api/appointments/{cited.json()['id']}/status",
            json={"status": "CONFIRMED", "version": cited.json()["version"]},
            headers=auth(reception),
        )
        assert confirmed.status_code == 200, confirmed.text
        opened = client.post(
            "/api/medical-records",
            json={"patient_id": patient_id},
            headers=auth(doctor),
        )
        assert opened.status_code == 201, opened.text
        hidden = client.get("/api/medical-records", headers=auth(reception))
        assert hidden.status_code == 403
        visible = client.get(
            f"/api/medical-records/patient/{patient_id}",
            headers=auth(doctor),
        )
        assert visible.status_code == 200
        assert visible.json()["total"] == 1

        def notified() -> bool:
            listing = client.get("/api/notifications", headers=auth(doctor))
            if listing.status_code != 200:
                return False
            return any(item["event_type"] == "appointment.confirmed" for item in listing.json()["items"])

        wait_until(notified)

    dsn = os.environ.get(
        "MEDICORE_PATIENTS_DSN",
        "postgresql://medicore_patients:local-patients-password@127.0.0.1:5432/medicore_patients",
    )
    with psycopg.connect(dsn) as connection:
        row = connection.execute("SELECT code FROM patients WHERE email = %s", (email,)).fetchone()
    assert row is not None
    assert str(row[0]).startswith("PAC-")

    tls = httpx.get(TLS + "/", timeout=20.0, verify=False)
    assert tls.status_code == 200
    assert "MediCore" in tls.text


def test_limite_de_login() -> None:
    def once(_: int) -> int:
        with httpx.Client(base_url=GATEWAY, timeout=20.0) as client:
            return client.post(
                "/api/auth/login",
                data={"username": "admin@medicore.example", "password": "clave-incorrecta"},
            ).status_code

    with ThreadPoolExecutor(max_workers=20) as pool:
        statuses = list(pool.map(once, range(30)))
    assert 429 in statuses
