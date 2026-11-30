"""Auth: identidades, Argon2, JWT y perfil del médico.

Sin AUTH_DATABASE_URL el estado sigue en memoria. Con esa URL, Alembic
prepara medicore_auth y las sesiones se guardan en PostgreSQL.
"""

from pathlib import Path
from uuid import UUID

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import sessionmaker

from app.domain import AuthStore
from app.schemas import LogoutIn, PasswordIn, RefreshIn, RegisterIn, RolePatch, SignupIn, UserPatch
from app.settings import Settings
from medicore_common.database import make_engine, ping, upgrade
from medicore_common.platform import install, ready_response, require_internal, require_roles
from medicore_common.problems import Problem
from medicore_common.tokens import AccessClaims, public_pem

SERVICE_NAME = "auth-service"
ROOT = Path(__file__).resolve().parents[1]


def create_app(settings: Settings | None = None) -> FastAPI:
    current = settings or Settings.from_env()
    app = FastAPI(
        title="MediCore Auth",
        version="0.3.0",
        description="Identidades y sesiones.",
    )
    install(app, SERVICE_NAME)
    # Auth consulta su propia base. Llamarse por HTTP bloquearía el único worker.
    app.state.auth_base_url = ""
    app.state.public_key = current.public_key
    app.state.internal_token = current.internal_token
    app.state.database_url = current.database_url
    if current.database_url:
        from app.sqlstore import SqlAuthStore

        upgrade(current.database_url, ROOT)
        engine = make_engine(current.database_url)
        factory = sessionmaker(bind=engine, expire_on_commit=False)
        store = SqlAuthStore(current, factory)
        store.ensure_seed()
        app.state.engine = engine
        app.state.store = store
    else:
        app.state.engine = None
        app.state.store = AuthStore(settings=current)
        app.state.store.reset()

    @app.get("/health/live")
    def live() -> dict[str, str]:
        return {"status": "ok", "service": SERVICE_NAME}

    @app.get("/health/ready")
    def ready() -> JSONResponse:
        if app.state.engine is None:
            return ready_response(SERVICE_NAME)
        database = "ok" if ping(app.state.engine) else "unavailable"
        return ready_response(SERVICE_NAME, database=database, storage="postgresql")

    @app.post("/auth/login")
    def login(form: OAuth2PasswordRequestForm = Depends()) -> dict[str, object]:
        return app.state.store.login(form.username, form.password)

    @app.post("/auth/refresh")
    def refresh(body: RefreshIn) -> dict[str, object]:
        return app.state.store.refresh(body.refresh_token)

    @app.post("/auth/logout", status_code=204)
    def logout(
        body: LogoutIn,
        claims: AccessClaims = Depends(require_roles("ADMIN", "DOCTOR", "RECEPTIONIST")),
    ) -> None:
        app.state.store.logout(UUID(claims.sub), body.refresh_token)

    @app.get("/auth/me")
    def me(
        claims: AccessClaims = Depends(require_roles("ADMIN", "DOCTOR", "RECEPTIONIST")),
    ) -> dict[str, object]:
        user = app.state.store.require_active(UUID(claims.sub), claims.role)
        return app.state.store.public_view(user)

    @app.post("/auth/signup", status_code=201)
    def signup(body: SignupIn) -> dict[str, object]:
        return app.state.store.signup(
            body.email,
            body.password,
            body.full_name,
            body.role,
            body.specialty,
            body.license_number,
        )

    @app.post("/auth/register", status_code=201)
    def register(
        body: RegisterIn,
        claims: AccessClaims = Depends(require_roles("ADMIN")),
    ) -> dict[str, object]:
        actor = app.state.store.require_active(UUID(claims.sub), claims.role)
        return app.state.store.register(
            actor.id,
            body.email,
            body.password,
            body.full_name,
            body.role,
            body.specialty,
            body.license_number,
        )

    @app.patch("/auth/password", status_code=204)
    def password(
        body: PasswordIn,
        claims: AccessClaims = Depends(require_roles("ADMIN", "DOCTOR", "RECEPTIONIST")),
    ) -> None:
        app.state.store.change_password(UUID(claims.sub), body.current_password, body.new_password)

    @app.get("/users")
    def users(
        request: Request,
        claims: AccessClaims = Depends(require_roles("ADMIN")),
        role: str | None = None,
        status: str | None = None,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, object]:
        app.state.store.require_active(UUID(claims.sub), claims.role)
        _check_page(page, page_size)
        return request.app.state.store.list_users(page, page_size, role, status)

    @app.get("/users/{user_id}")
    def user_detail(
        user_id: UUID,
        claims: AccessClaims = Depends(require_roles("ADMIN", "DOCTOR", "RECEPTIONIST")),
    ) -> dict[str, object]:
        app.state.store.require_active(UUID(claims.sub), claims.role)
        if claims.role != "ADMIN" and claims.sub != str(user_id):
            raise Problem(403, "Prohibido", "Solo un administrador ve otras cuentas.")
        return app.state.store.get_user(user_id)

    @app.patch("/users/{user_id}")
    def user_patch(
        user_id: UUID,
        body: UserPatch,
        claims: AccessClaims = Depends(require_roles("ADMIN", "DOCTOR")),
    ) -> dict[str, object]:
        actor = app.state.store.require_active(UUID(claims.sub), claims.role)
        return app.state.store.update_account(
            actor,
            user_id,
            body.full_name,
            body.status,
            body.specialty,
            body.license_number,
        )

    @app.patch("/users/{user_id}/role")
    def user_role(
        user_id: UUID,
        body: RolePatch,
        claims: AccessClaims = Depends(require_roles("ADMIN")),
    ) -> dict[str, object]:
        actor = app.state.store.require_active(UUID(claims.sub), claims.role)
        return app.state.store.change_role(
            actor.id,
            user_id,
            body.role,
            body.specialty,
            body.license_number,
        )

    @app.get("/internal/users/{user_id}")
    def internal_user(user_id: UUID, _: None = Depends(require_internal)) -> dict[str, object]:
        return app.state.store.get_internal(user_id)

    @app.get("/internal/public-key", response_class=PlainTextResponse)
    def internal_public_key(_: None = Depends(require_internal)) -> str:
        return public_pem(app.state.public_key)

    return app


def _check_page(page: int, page_size: int) -> None:
    if page < 1 or page_size < 1 or page_size > 100:
        raise Problem(422, "Solicitud inválida", "page debe ser >= 1 y page_size entre 1 y 100.")


app = create_app()
