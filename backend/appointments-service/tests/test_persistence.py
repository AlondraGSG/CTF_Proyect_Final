"""PostgreSQL y RabbitMQ reales. Se omite si MEDICARE_INTEGRATION no vale 1."""

import json
import os
import sys
import time
from pathlib import Path

import anyio
import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text

pytestmark = pytest.mark.skipif(
    os.environ.get("MEDICORE_INTEGRATION") != "1",
    reason="Requiere PostgreSQL y RabbitMQ en 127.0.0.1",
)

RABBIT = "amqp://medicore:local-rabbit-password@127.0.0.1:5672/"
URLS = {
    "auth-service": (
        "postgresql+psycopg://medicore_auth:local-auth-password@127.0.0.1:5432/medicore_auth"
    ),
    "patients-service": (
        "postgresql+psycopg://medicore_patients:local-patients-password"
        "@127.0.0.1:5432/medicore_patients"
    ),
    "appointments-service": (
        "postgresql+psycopg://medicore_appointments:local-appointments-password"
        "@127.0.0.1:5432/medicore_appointments"
    ),
    "medical-records-service": (
        "postgresql+psycopg://medicore_records:local-records-password"
        "@127.0.0.1:5432/medicore_records"
    ),
    "notifications-service": (
        "postgresql+psycopg://medicore_notifications:local-notifications-password"
        "@127.0.0.1:5432/medicore_notifications"
    ),
}


class RoutingTransport(httpx.BaseTransport):
    def __init__(self, routes: dict[str, object]) -> None:
        self._inner = {
            host: httpx.ASGITransport(app=app)  # type: ignore[arg-type]
            for host, app in routes.items()
        }

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        transport = self._inner[request.url.host]

        async def fetch() -> httpx.Response:
            response = await transport.handle_async_request(request)
            body = await response.aread()
            return httpx.Response(
                status_code=response.status_code,
                headers=response.headers,
                content=body,
                request=request,
            )

        return anyio.run(fetch)


def boot(service: str, client: httpx.Client | None = None, **fields: object):
    backend = Path(__file__).resolve().parents[2]
    saved = {
        key: sys.modules.pop(key)
        for key in list(sys.modules)
        if key == "app" or key.startswith("app.")
    }
    sys.path.insert(0, str(backend / service))
    try:
        import app.main as loaded

        settings = loaded.Settings(database_url=URLS[service], rabbitmq_url=RABBIT, **fields)
        if client is None:
            application = loaded.create_app(settings)
        else:
            application = loaded.create_app(settings, client=client)
        application.state.kept_modules = {
            key: sys.modules[key]
            for key in list(sys.modules)
            if key == "app" or key.startswith("app.")
        }
        return application
    finally:
        for key in list(sys.modules):
            if key == "app" or key.startswith("app."):
                del sys.modules[key]
        sys.path.pop(0)
        sys.modules.update(saved)


def wipe(engine) -> None:
    with engine.begin() as connection:
        rows = connection.execute(
            text(
                "SELECT tablename FROM pg_tables "
                "WHERE schemaname = 'public' AND tablename <> 'alembic_version'"
            )
        ).all()
        if rows:
            names = ", ".join(row[0] for row in rows)
            connection.execute(text(f"TRUNCATE {names} RESTART IDENTITY CASCADE"))


def wait_until(predicate, timeout: float = 20) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.4)
    raise AssertionError("La condición no se cumplió a tiempo.")


def test_outbox_proyeccion_y_aviso() -> None:
    from medicore_common.tokens import generate_keypair

    private, public = generate_keypair()
    auth_app = boot("auth-service", private_key=private, public_key=public)
    patients_app = boot("patients-service", public_key=public)
    directory = httpx.Client(
        transport=RoutingTransport({"auth": auth_app, "patients": patients_app}),
        timeout=5.0,
    )
    appointments_app = boot(
        "appointments-service",
        client=directory,
        public_key=public,
        auth_base_url="http://auth",
        patients_base_url="http://patients",
    )
    records_app = boot(
        "medical-records-service",
        client=directory,
        public_key=public,
        auth_base_url="http://auth",
        patients_base_url="http://patients",
    )
    notices_app = boot("notifications-service", public_key=public)
    for application in (patients_app, appointments_app, records_app, notices_app, auth_app):
        wipe(application.state.engine)
    auth_app.state.store.ensure_seed()

    with (
        TestClient(auth_app) as auth,
        TestClient(patients_app) as patients,
        TestClient(appointments_app) as appointments,
        TestClient(records_app) as records,
        TestClient(notices_app) as notices,
    ):
        admin = auth.post(
            "/auth/login",
            data={"username": "admin@medicore.example", "password": "Medicore-Admin-Demo-2026"},
        )
        assert admin.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        registered = auth.post(
            "/auth/register",
            json={
                "email": "bruno.salas@gmail.com",
                "password": "Medicore-Doctor-B-2026",
                "full_name": "Bruno Salas",
                "role": "DOCTOR",
                "specialty": "Medicina familiar",
                "license_number": "MED-DEMO-0002",
            },
            headers=admin_headers,
        )
        assert registered.status_code == 201
        elena = auth.post(
            "/auth/login",
            data={
                "username": "elena.rios@medicore.example",
                "password": "Medicore-Doctor-Demo-2026",
            },
        )
        elena_headers = {"Authorization": f"Bearer {elena.json()['access_token']}"}
        bruno = auth.post(
            "/auth/login",
            data={
                "username": "bruno.salas@gmail.com",
                "password": "Medicore-Doctor-B-2026",
            },
        )
        bruno_headers = {"Authorization": f"Bearer {bruno.json()['access_token']}"}
        bruno_id = auth.get("/auth/me", headers=bruno_headers).json()["id"]
        reception = auth.post(
            "/auth/login",
            data={
                "username": "recepcion@medicore.example",
                "password": "Medicore-Reception-Demo-2026",
            },
        )
        staff = {"Authorization": f"Bearer {reception.json()['access_token']}"}
        created = patients.post(
            "/patients",
            json={
                "given_name": "Ana",
                "family_name": "López",
                "birth_date": "1990-04-02",
                "sex": "FEMALE",
                "phone": "5512345678",
                "email": "ana.lopez@medicore.example",
                "address": "Calle Falsa 123",
            },
            headers=staff,
        )
        assert created.status_code == 201
        patient_id = created.json()["id"]
        cited = appointments.post(
            "/appointments",
            json={
                "patient_id": patient_id,
                "doctor_id": bruno_id,
                "starts_at": "2026-11-30T09:00:00-06:00",
                "reason": "Control administrativo",
            },
            headers=staff,
        )
        assert cited.status_code == 201, cited.text
        appointment_id = cited.json()["id"]
        opened = records.post(
            "/medical-records",
            json={"patient_id": patient_id},
            headers=elena_headers,
        )
        assert opened.status_code == 201, opened.text
        hidden = records.get(f"/medical-records/patient/{patient_id}", headers=bruno_headers)
        assert hidden.json()["total"] == 0
        confirmed = appointments.patch(
            f"/appointments/{appointment_id}/status",
            json={"status": "CONFIRMED", "version": cited.json()["version"]},
            headers=staff,
        )
        assert confirmed.status_code == 200, confirmed.text

        def granted() -> bool:
            found = records.get(f"/medical-records/patient/{patient_id}", headers=bruno_headers)
            return found.status_code == 200 and found.json()["total"] == 1

        wait_until(granted)
        renamed = patients.put(
            f"/patients/{patient_id}",
            json={
                "given_name": "Ana",
                "family_name": "López Díaz",
                "birth_date": "1990-04-02",
                "sex": "FEMALE",
                "phone": "5512345678",
                "email": "ana.lopez@medicore.example",
                "address": "Calle Falsa 123",
            },
            headers=staff,
        )
        assert renamed.status_code == 200

        def projected() -> bool:
            current = appointments.get(f"/appointments/{appointment_id}", headers=staff)
            return current.json().get("patient_name") == "Ana López Díaz"

        wait_until(projected)

        def notified() -> bool:
            listing = notices.get("/notifications", headers=bruno_headers)
            types = {item["event_type"] for item in listing.json()["items"]}
            return "appointment.confirmed" in types

        wait_until(notified)
        with appointments_app.state.engine.connect() as connection:
            pending = connection.execute(
                text("SELECT count(*) FROM outbox WHERE published_at IS NULL")
            ).scalar_one()
            raw = connection.execute(
                text("SELECT body FROM outbox WHERE event_type = 'appointment.confirmed'")
            ).scalar_one()
        assert pending == 0
        message = json.loads(raw)
        before = notices.get("/notifications", headers=bruno_headers).json()["total"]
        notices_app.state.store.apply_event(message)
        notices_app.state.store.apply_event(message)
        after = notices.get("/notifications", headers=bruno_headers).json()["total"]
        assert after == before
