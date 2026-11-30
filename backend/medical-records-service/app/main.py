"""Medical Records: expediente, notas y concesiones."""

import threading
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

import httpx
from fastapi import Depends, FastAPI, Query

from app.directory import RemoteDirectory
from app.domain import RecordStore
from app.models import OutboxRow
from app.schemas import EntryIn, GrantIn, ProjectionIn, RecordIn
from app.settings import Settings
from medicore_common.database import ping, prepare
from medicore_common.platform import install, ready_response, require_internal, require_roles
from medicore_common.problems import Problem
from medicore_common.runtime import start_consumer, start_relay
from medicore_common.tokens import AccessClaims

SERVICE_NAME = "medical-records-service"
ROOT = Path(__file__).resolve().parents[1]
CLINICAL = ("ADMIN", "DOCTOR", "RECEPTIONIST")


def create_app(settings: Settings | None = None, client: httpx.Client | None = None) -> FastAPI:
    current = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        stop = threading.Event()
        if app.state.engine is not None and current.rabbitmq_url:
            start_relay(app.state.session_factory, current.rabbitmq_url, OutboxRow, stop)
            start_consumer(
                current.rabbitmq_url,
                "records.access",
                app.state.store.apply_appointment_event,
                stop,
            )
        yield
        stop.set()

    app = FastAPI(
        title="MediCore Medical Records",
        version="0.4.0",
        description="Expedientes ficticios.",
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
        from app.sqlstore import SqlRecordStore

        engine, factory = prepare(current.database_url, ROOT)
        app.state.engine = engine
        app.state.session_factory = factory
        app.state.store = SqlRecordStore(factory, directory)
    else:
        app.state.engine = None
        app.state.session_factory = None
        app.state.store = RecordStore(directory=directory)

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

    @app.post("/medical-records", status_code=201)
    def create(
        body: RecordIn,
        claims: AccessClaims = Depends(require_roles("DOCTOR")),
    ) -> dict[str, object]:
        doctor_id, _role = actor(claims)
        return app.state.store.create(body.patient_id, doctor_id)

    @app.get("/medical-records")
    def listing(
        claims: AccessClaims = Depends(require_roles(*CLINICAL)),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.list_records(actor_id, role, page, page_size)

    @app.get("/medical-records/patient/{patient_id}")
    def by_patient(
        patient_id: UUID,
        claims: AccessClaims = Depends(require_roles(*CLINICAL)),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.by_patient_id(patient_id, actor_id, role)

    @app.get("/medical-records/{record_id}")
    def detail(
        record_id: UUID,
        claims: AccessClaims = Depends(require_roles(*CLINICAL)),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.get(record_id, actor_id, role)

    @app.post("/medical-records/{record_id}/entries", status_code=201)
    def add_entry(
        record_id: UUID,
        body: EntryIn,
        claims: AccessClaims = Depends(require_roles("DOCTOR")),
    ) -> dict[str, object]:
        author_id, _role = actor(claims)
        return app.state.store.add_entry(
            record_id,
            author_id,
            body.note,
            body.symptoms,
            body.diagnoses,
        )

    @app.get("/medical-records/{record_id}/entries")
    def entries(
        record_id: UUID,
        claims: AccessClaims = Depends(require_roles(*CLINICAL)),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.list_entries(record_id, actor_id, role)

    @app.post("/medical-records/{record_id}/access")
    def access(
        record_id: UUID,
        body: GrantIn,
        claims: AccessClaims = Depends(require_roles("ADMIN", "DOCTOR")),
    ) -> dict[str, object]:
        actor_id, role = actor(claims)
        return app.state.store.grant(record_id, actor_id, role, body.doctor_id, body.level)

    @app.post("/internal/record-access")
    def project(
        body: ProjectionIn,
        _: None = Depends(require_internal),
    ) -> dict[str, str]:
        return app.state.store.project_appointment(
            body.patient_id,
            body.doctor_id,
            body.appointment_id,
        )

    return app


app = create_app()
