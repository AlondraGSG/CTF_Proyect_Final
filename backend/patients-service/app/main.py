"""Patients: registro administrativo ficticio."""

import threading
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

from fastapi import Depends, FastAPI, Query

from app.domain import PatientStore
from app.models import OutboxRow
from app.schemas import PatientIn, StatusIn
from app.settings import Settings
from medicore_common.database import ping, prepare
from medicore_common.platform import install, ready_response, require_internal, require_roles
from medicore_common.runtime import start_relay
from medicore_common.tokens import AccessClaims

SERVICE_NAME = "patients-service"
ROOT = Path(__file__).resolve().parents[1]
READ_ROLES = ("ADMIN", "DOCTOR", "RECEPTIONIST")
WRITE_ROLES = ("ADMIN", "RECEPTIONIST")


def create_app(settings: Settings | None = None) -> FastAPI:
    current = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        stop = threading.Event()
        if app.state.engine is not None and current.rabbitmq_url:
            start_relay(app.state.session_factory, current.rabbitmq_url, OutboxRow, stop)
        yield
        stop.set()

    app = FastAPI(
        title="MediCore Patients",
        version="0.4.0",
        description="Pacientes ficticios.",
        lifespan=lifespan,
    )
    install(app, SERVICE_NAME)
    app.state.public_key = current.public_key
    app.state.internal_token = current.internal_token
    if current.database_url:
        from app.sqlstore import SqlPatientStore

        engine, factory = prepare(current.database_url, ROOT)
        app.state.engine = engine
        app.state.session_factory = factory
        app.state.store = SqlPatientStore(factory)
    else:
        app.state.engine = None
        app.state.session_factory = None
        app.state.store = PatientStore()

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "ok", "service": SERVICE_NAME}

    @app.get("/health/ready")
    def ready():
        if app.state.engine is None:
            return ready_response(SERVICE_NAME)
        database = "ok" if ping(app.state.engine) else "unavailable"
        return ready_response(SERVICE_NAME, database=database, storage="postgresql")

    @app.post("/patients", status_code=201)
    def create(
        body: PatientIn,
        claims: AccessClaims = Depends(require_roles(*WRITE_ROLES)),
    ) -> dict[str, object]:
        return app.state.store.create(body.model_dump(), actor_id=UUID(claims.sub))

    @app.get("/patients")
    def listing(
        _: AccessClaims = Depends(require_roles(*READ_ROLES)),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        status: str | None = None,
        q: str | None = None,
    ) -> dict[str, object]:
        return app.state.store.list_patients(page, page_size, status, q)

    @app.get("/patients/search")
    def search(
        q: str = Query(min_length=2, max_length=80),
        _: AccessClaims = Depends(require_roles(*READ_ROLES)),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
    ) -> dict[str, object]:
        return app.state.store.list_patients(page, page_size, None, q)

    @app.get("/patients/{patient_id}")
    def detail(
        patient_id: UUID,
        _: AccessClaims = Depends(require_roles(*READ_ROLES)),
    ) -> dict[str, object]:
        return app.state.store.get(patient_id)

    @app.put("/patients/{patient_id}")
    def update(
        patient_id: UUID,
        body: PatientIn,
        claims: AccessClaims = Depends(require_roles(*WRITE_ROLES)),
    ) -> dict[str, object]:
        return app.state.store.update(patient_id, body.model_dump(), actor_id=UUID(claims.sub))

    @app.patch("/patients/{patient_id}/status")
    def status(
        patient_id: UUID,
        body: StatusIn,
        claims: AccessClaims = Depends(require_roles(*WRITE_ROLES)),
    ) -> dict[str, object]:
        return app.state.store.set_status(patient_id, body.status, actor_id=UUID(claims.sub))

    @app.get("/internal/patients/{patient_id}")
    def internal(
        patient_id: UUID,
        _: None = Depends(require_internal),
    ) -> dict[str, object]:
        return app.state.store.internal(patient_id)

    return app


app = create_app()
