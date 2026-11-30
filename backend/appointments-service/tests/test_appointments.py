import os
import sys
from datetime import datetime
from pathlib import Path
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

import anyio
import httpx
import pytest
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey
from fastapi.testclient import TestClient

from app.directory import DoctorSnapshot, PatientSnapshot
from app.domain import AppointmentStore
from app.main import create_app
from app.settings import Settings
from medicore_common.problems import Problem
from medicore_common.tokens import generate_keypair, issue_access

os.environ["MEDICORE_ARGON_TEST"] = "1"
ZONE = ZoneInfo("America/Mexico_City")
SLOT = datetime(2026, 11, 30, 15, 0, tzinfo=ZONE)


class StaticDirectory:
    def __init__(self) -> None:
        self.doctor_id = uuid4()
        self.patient_id = uuid4()

    def doctor(self, doctor_id: UUID) -> DoctorSnapshot:
        if doctor_id != self.doctor_id:
            raise Problem(422, "Solicitud inválida", "El médico no está activo.")
        return DoctorSnapshot(doctor_id, "Elena Ríos", "ACTIVE")

    def patient(self, patient_id: UUID) -> PatientSnapshot:
        if patient_id != self.patient_id:
            raise Problem(422, "Solicitud inválida", "El paciente no está activo.")
        return PatientSnapshot(patient_id, "PAC-00001", "Ana López", "ACTIVE")


@pytest.fixture
def world() -> tuple[TestClient, StaticDirectory, RSAPrivateKey]:
    private, public = generate_keypair()
    application = create_app(Settings(public_key=public))
    directory = StaticDirectory()
    application.state.store = AppointmentStore(directory, "America/Mexico_City")  # type: ignore[arg-type]
    return TestClient(application), directory, private


def headers(private: RSAPrivateKey, role: str, subject: UUID) -> dict[str, str]:
    return {"Authorization": f"Bearer {issue_access(private, str(subject), role)}"}


def test_solapamiento_horario_y_permisos(
    world: tuple[TestClient, StaticDirectory, RSAPrivateKey],
) -> None:
    http, directory, private = world
    staff = headers(private, "RECEPTIONIST", uuid4())
    payload = {
        "patient_id": str(directory.patient_id),
        "doctor_id": str(directory.doctor_id),
        "starts_at": SLOT.isoformat(),
        "reason": "Control administrativo",
    }
    created = http.post("/appointments", json=payload, headers=staff)
    assert created.status_code == 201
    first = created.json()
    overlap = http.post("/appointments", json=payload, headers=staff)
    assert overlap.status_code == 409

    weekend = dict(payload)
    weekend["starts_at"] = datetime(2026, 11, 28, 15, 0, tzinfo=ZONE).isoformat()
    assert http.post("/appointments", json=weekend, headers=staff).status_code == 422

    doctor = headers(private, "DOCTOR", directory.doctor_id)
    assert http.post("/appointments", json=payload, headers=doctor).status_code == 403
    listed = http.get("/appointments", headers=doctor)
    assert listed.json()["total"] == 1

    cancelled = http.patch(
        f"/appointments/{first['id']}/cancel",
        json={"reason": "El paciente avisó", "version": first["version"]},
        headers=staff,
    )
    assert cancelled.status_code == 200
    again = http.post("/appointments", json=payload, headers=staff)
    assert again.status_code == 201
    confirmed = http.patch(
        f"/appointments/{again.json()['id']}/status",
        json={"status": "CONFIRMED", "version": again.json()["version"]},
        headers=staff,
    )
    assert confirmed.status_code == 200
    illegal = http.patch(
        f"/appointments/{again.json()['id']}/status",
        json={"status": "CONFIRMED", "version": confirmed.json()["version"]},
        headers=staff,
    )
    assert illegal.status_code == 409


def test_disponibilidad(world: tuple[TestClient, StaticDirectory, RSAPrivateKey]) -> None:
    http, directory, private = world
    staff = headers(private, "ADMIN", uuid4())
    free = http.get(
        "/appointments/availability",
        params={"doctor_id": str(directory.doctor_id), "on": SLOT.isoformat()},
        headers=staff,
    )
    assert free.status_code == 200
    assert SLOT.isoformat() in free.json()["slots"]
    assert len(free.json()["slots"]) == 20


class RoutingTransport(httpx.BaseTransport):
    def __init__(self, routes: dict[str, object]) -> None:
        self._inner = {
            host: httpx.ASGITransport(app=app)  # type: ignore[arg-type]
            for host, app in routes.items()
        }

    def handle_request(self, request: httpx.Request) -> httpx.Response:
        transport = self._inner.get(request.url.host)
        if transport is None:
            raise httpx.ConnectError(f"sin destino {request.url.host}")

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


def import_fresh(service: str) -> object:
    backend = Path(__file__).resolve().parents[2]
    saved = {
        key: sys.modules.pop(key)
        for key in list(sys.modules)
        if key == "app" or key.startswith("app.")
    }
    sys.path.insert(0, str(backend / service))
    try:
        import app.main as loaded

        module = loaded
        for key in list(sys.modules):
            if key == "app" or key.startswith("app."):
                del sys.modules[key]
        return module
    finally:
        sys.path.pop(0)
        sys.modules.update(saved)


def test_cita_con_auth_y_patients_reales() -> None:
    auth_main = import_fresh("auth-service")
    auth_app = auth_main.create_app()  # type: ignore[attr-defined]
    public = auth_app.state.public_key
    patients_main = import_fresh("patients-service")
    patients_app = patients_main.create_app(patients_main.Settings(public_key=public))  # type: ignore[attr-defined]

    with TestClient(auth_app) as auth, TestClient(patients_app) as patients:
        admin = auth.post(
            "/auth/login",
            data={"username": "admin@medicore.example", "password": "Medicore-Admin-Demo-2026"},
        )
        assert admin.status_code == 200
        admin_headers = {"Authorization": f"Bearer {admin.json()['access_token']}"}
        doctor = auth.post(
            "/auth/login",
            data={
                "username": "elena.rios@medicore.example",
                "password": "Medicore-Doctor-Demo-2026",
            },
        )
        doctor_headers = {
            "Authorization": f"Bearer {doctor.json()['access_token']}",
        }
        doctor_id = auth.get("/auth/me", headers=doctor_headers).json()["id"]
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
        directory = httpx.Client(
            transport=RoutingTransport({"auth": auth_app, "patients": patients_app}),
            timeout=2.0,
        )
        application = create_app(
            Settings(
                public_key=public,
                auth_base_url="http://auth",
                patients_base_url="http://patients",
            ),
            client=directory,
        )
        appointments = TestClient(application)
        booked = appointments.post(
            "/appointments",
            json={
                "patient_id": created.json()["id"],
                "doctor_id": doctor_id,
                "starts_at": SLOT.isoformat(),
                "reason": "Primera visita",
            },
            headers=staff,
        )
        assert booked.status_code == 201
        assert booked.json()["patient_code"] == "PAC-00001"
        assert booked.json()["doctor_name"] == "Elena Ríos"
        assert admin_headers["Authorization"].startswith("Bearer ")
