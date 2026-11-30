"""Notifications: avisos propios del tablero."""

import threading
from contextlib import asynccontextmanager
from pathlib import Path
from uuid import UUID

from fastapi import Depends, FastAPI, Query, Request, Response

from app.domain import NoticeStore, reject_clinical_keys
from app.schemas import NoticeIn
from app.settings import Settings
from medicore_common.database import ping, prepare
from medicore_common.platform import install, ready_response, require_internal, require_roles
from medicore_common.problems import Problem
from medicore_common.runtime import start_consumer
from medicore_common.tokens import AccessClaims

SERVICE_NAME = "notifications-service"
ROOT = Path(__file__).resolve().parents[1]
ROLES = ("ADMIN", "DOCTOR", "RECEPTIONIST")


def create_app(settings: Settings | None = None) -> FastAPI:
    current = settings or Settings.from_env()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        stop = threading.Event()
        if app.state.engine is not None and current.rabbitmq_url:
            start_consumer(
                current.rabbitmq_url,
                "notifications.events",
                app.state.store.apply_event,
                stop,
            )
        yield
        stop.set()

    app = FastAPI(
        title="MediCore Notifications",
        version="0.4.0",
        description="Avisos internos.",
        lifespan=lifespan,
    )
    install(app, SERVICE_NAME)
    app.state.public_key = current.public_key
    app.state.internal_token = current.internal_token
    if current.database_url:
        from app.sqlstore import SqlNoticeStore

        engine, factory = prepare(current.database_url, ROOT)
        app.state.engine = engine
        app.state.session_factory = factory
        app.state.store = SqlNoticeStore(factory)
    else:
        app.state.engine = None
        app.state.session_factory = None
        app.state.store = NoticeStore()

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "ok", "service": SERVICE_NAME}

    @app.get("/health/ready")
    def ready():
        if app.state.engine is None:
            return ready_response(SERVICE_NAME)
        database = "ok" if ping(app.state.engine) else "unavailable"
        return ready_response(SERVICE_NAME, database=database, storage="postgresql")

    @app.get("/notifications")
    def listing(
        claims: AccessClaims = Depends(require_roles(*ROLES)),
        page: int = Query(1, ge=1),
        page_size: int = Query(20, ge=1, le=100),
        unread: bool | None = None,
    ) -> dict[str, object]:
        return app.state.store.list_for(UUID(claims.sub), unread, page, page_size)

    @app.get("/notifications/{notice_id}")
    def detail(
        notice_id: UUID,
        claims: AccessClaims = Depends(require_roles(*ROLES)),
    ) -> dict[str, object]:
        return app.state.store.get(notice_id, UUID(claims.sub))

    @app.patch("/notifications/{notice_id}/read")
    def mark_read(
        notice_id: UUID,
        claims: AccessClaims = Depends(require_roles(*ROLES)),
    ) -> dict[str, object]:
        return app.state.store.mark_read(notice_id, UUID(claims.sub))

    @app.post("/internal/notifications")
    async def ingest(
        request: Request,
        response: Response,
        _: None = Depends(require_internal),
    ) -> dict[str, object]:
        payload = await request.json()
        if not isinstance(payload, dict):
            raise Problem(422, "Solicitud inválida", "El aviso debe ser un objeto.")
        reject_clinical_keys(payload)
        body = NoticeIn.model_validate(payload)
        created, status = app.state.store.create(
            body.recipient_user_id,
            body.event_id,
            body.event_type,
            body.title.strip(),
            body.body.strip(),
        )
        response.status_code = status
        return created

    return app


app = create_app()
