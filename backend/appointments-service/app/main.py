"""Appointments: agenda, solapamiento y estados."""

import threading
from contextlib import asynccontextmanager
from datetime import datetime
from pathlib import Path
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, Query

from app.directory import RemoteDirectory
from app.domain import AppointmentStore
from app.models import OutboxRow
from app.schemas import AppointmentIn, AppointmentUpdate, CancelIn, StatusIn
from app.settings import Settings
from medicore_common.database import ping, prepare
from medicore_common.platform import install, ready_response, require_roles
from medicore_common.problems import Problem
from medicore_common.runtime import start_consumer, start_relay
from medicore_common.tokens import AccessClaims

SERVICE_NAME = "appointments-service"
ROOT = Path(__file__).resolve().parents[1]
STAFF = ("ADMIN", "RECEPTIONIST")
READERS = ("ADMIN", "RECEPTIONIST", "DOCTOR")


def create_app(settings: Settings | None = None, client: httpx.Client | None = None) -> FastAPI:
    current = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        stop = threading.Event()
        if app.state.engine is not None and current.rabbitmq_url:
            start_relay(app.state.session_factory, current.rabbitmq_url, OutboxRow, stop)
            start_consumer(
                current.rabbitmq_url,
                "appointments.directory",
                app.state.store.apply_patient_event,
                stop,
            )
        yield
        stop.set()

    app = FastAPI(
        title="MediCore Appointments",
        version="0.4.0",
        description="Agenda.",
        lifespan=lifespan,
    )
    install(app, SERVICE_NAME)
    http = client or httpx.Client(timeout=2.0)
    directory = RemoteDirectory(
        current.auth_base_url,
        current.patients_base_url,
        current.internal_token,
        http,
    )
    app.state.public_key = current.public_key
    app.state.internal_token = current.internal_token
    app.state.http = http
    if current.database_url:
        from app.sqlstore import SqlAppointmentStore

        engine, factory = prepare(current.database_url, ROOT)
        app.state.engine = engine
        app.state.session_factory = factory
        app.state.store = SqlAppointmentStore(factory, directory, current.clinic_timezone)
    else:
        app.state.engine = None
        app.state.session_factory = None
        app.state.store = AppointmentStore(directory=directory, timezone=current.clinic_timezone)

    def actor(claims: AccessClaims) -> tuple[UUID, str]:
        try:
            return UUID(claims.sub), claims.role
        except ValueError as exc:
            raise Problem(401, "No autenticado", "El token de acceso no es válido.") from exc

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "ok", "service": SERVICE_NAME}

    @app.get("/health/ready")
    def ready():
        if app.state.engine is None:
            return ready_response(SERVICE_NAME)
        database = "ok" if ping(app.state.engine) else "unavailable"
        return ready_response(SERVICE_NAME, database=database, storage="postgresql")

    @app.post("/appointments", status_code=201)
    def create(
        body: AppointmentIn,
        claims: AccessClaims = Depends(require_roles(*STAFF)),
    ) -> dict[str, object]:
        return app.state.store.create(
            body.patient_id,
            body.doctor_id,
            body.starts_at,
            body.reason,
            actor_id=UUID(claims.sub),
        )

    @app.get("/appointments")
    def listing(
        claims: AccessClaims = Depends(require_roles(*READERS)),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        doctor_id: UUID | None = None,
        patient_id: UUID | None = None,
        status: str | None = None,
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.list_items(
            page, page_size, doctor_id, patient_id, status, actor_id, role
        )

    @app.get("/appointments/availability")
    def availability(
        doctor_id: UUID,
        on: datetime,
        claims: AccessClaims = Depends(require_roles(*READERS)),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        if role == "DOCTOR" and actor_id != doctor_id:
            raise Problem(403, "Prohibido", "El médico solo consulta su agenda.")
        return app.state.store.availability(doctor_id, on)

    @app.get("/appointments/stats")
    def stats(
        claims: AccessClaims = Depends(require_roles(*READERS)),
        doctor_id: UUID | None = None,
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.stats(actor_id, role, doctor_id)

    @app.get("/appointments/doctor/{doctor_id}")
    def by_doctor(
        doctor_id: UUID,
        claims: AccessClaims = Depends(require_roles(*READERS)),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.list_items(page, page_size, doctor_id, None, None, actor_id, role)

    @app.get("/appointments/{appointment_id}")
    def detail(
        appointment_id: UUID,
        claims: AccessClaims = Depends(require_roles(*READERS)),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.get(appointment_id, actor_id, role)

    @app.put("/appointments/{appointment_id}")
    def update(
        appointment_id: UUID,
        body: AppointmentUpdate,
        claims: AccessClaims = Depends(require_roles(*READERS)),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.update(
            appointment_id, body.starts_at, body.reason, body.version, actor_id, role
        )

    @app.patch("/appointments/{appointment_id}/cancel")
    def cancel(
        appointment_id: UUID,
        body: CancelIn,
        claims: AccessClaims = Depends(require_roles(*READERS)),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.cancel(appointment_id, body.reason, body.version, actor_id, role)

    @app.patch("/appointments/{appointment_id}/status")
    def status(
        appointment_id: UUID,
        body: StatusIn,
        claims: AccessClaims = Depends(require_roles(*READERS)),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.set_status(
            appointment_id, body.status, body.version, actor_id, role
        )

    return app


app = create_app()
