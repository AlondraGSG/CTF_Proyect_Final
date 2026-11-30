"""Piezas HTTP iguales para los cinco servicios."""

import json
import logging
import os
import secrets
import time
from collections.abc import Callable

import jwt
from fastapi import Depends, FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from opentelemetry import trace

from medicore_common.problems import (
    Problem,
    problem_response,
    unexpected_response,
    validation_response,
)
from medicore_common.telemetry import configure_telemetry
from medicore_common.tokens import AccessClaims, decode_access

logger = logging.getLogger("medicore")


def configure_logging() -> None:
    if logger.handlers:
        return
    handler = logging.StreamHandler()
    handler.setFormatter(logging.Formatter("%(message)s"))
    logger.addHandler(handler)
    logger.setLevel(logging.INFO)
    logger.propagate = False


def install(app: FastAPI, service_name: str) -> None:
    configure_logging()
    configure_telemetry(service_name)
    app.state.auth_base_url = os.environ.get("AUTH_BASE_URL", "").rstrip("/")
    app.add_exception_handler(Problem, problem_response)
    app.add_exception_handler(RequestValidationError, validation_response)

    async def unhandled(request: Request, exc: Exception) -> JSONResponse:
        logger.error(
            json.dumps(
                {
                    "service": service_name,
                    "path": request.url.path,
                    "error": exc.__class__.__name__,
                }
            )
        )
        return unexpected_response(request)

    app.add_exception_handler(Exception, unhandled)

    @app.middleware("http")
    async def access_log(request: Request, call_next: Callable) -> JSONResponse:
        started = time.perf_counter()
        tracer = trace.get_tracer("medicore")
        with tracer.start_as_current_span(f"{request.method} {request.url.path}") as span:
            span.set_attribute("http.request.method", request.method)
            span.set_attribute("url.path", request.url.path)
            response = await call_next(request)
            span.set_attribute("http.response.status_code", response.status_code)
        elapsed_ms = round((time.perf_counter() - started) * 1000, 2)
        logger.info(
            json.dumps(
                {
                    "service": service_name,
                    "method": request.method,
                    "path": request.url.path,
                    "status": response.status_code,
                    "duration_ms": elapsed_ms,
                }
            )
        )
        return response


def ready_response(
    service_name: str,
    database: str = "not_configured",
    storage: str = "memory",
) -> JSONResponse:
    ready = database == "ok"
    return JSONResponse(
        status_code=200 if ready else 503,
        content={
            "status": "ok" if ready else "not_ready",
            "service": service_name,
            "checks": {"database": database, "storage": storage},
        },
    )


def require_access(request: Request) -> AccessClaims:
    public_key = getattr(request.app.state, "public_key", None)
    if public_key is None:
        raise Problem(503, "No listo", "La clave pública de Auth no está configurada.")
    header = request.headers.get("authorization", "")
    if not header.lower().startswith("bearer "):
        raise Problem(401, "No autenticado", "Falta el token de acceso.")
    token = header.split(" ", 1)[1].strip()
    try:
        return decode_access(token, public_key)
    except jwt.PyJWTError as exc:
        raise Problem(401, "No autenticado", "El token de acceso no es válido.") from exc


def confirm_account(request: Request, claims: AccessClaims) -> None:
    """Si hay URL de Auth, el rol y el estado se leen ahora. El JWT solo no basta."""
    base = str(getattr(request.app.state, "auth_base_url", "") or "")
    if not base:
        return
    token = str(getattr(request.app.state, "internal_token", "") or "")
    try:
        import httpx

        response = httpx.get(
            f"{base}/internal/users/{claims.sub}",
            headers={"X-Internal-Token": token},
            timeout=2.0,
        )
    except httpx.HTTPError as exc:
        raise Problem(401, "No autenticado", "No se pudo confirmar la cuenta.") from exc
    if response.status_code != 200:
        raise Problem(401, "No autenticado", "La sesión ya no es válida.")
    body = response.json()
    if body.get("status") != "ACTIVE" or body.get("role") != claims.role:
        raise Problem(401, "No autenticado", "La sesión ya no coincide con la cuenta.")


def require_roles(*roles: str) -> Callable[..., AccessClaims]:
    def dependency(
        request: Request,
        claims: AccessClaims = Depends(require_access),
    ) -> AccessClaims:
        if claims.role not in roles:
            raise Problem(403, "Prohibido", "El rol no puede realizar esta operación.")
        confirm_account(request, claims)
        return claims

    return dependency


def require_internal(request: Request) -> None:
    expected = getattr(request.app.state, "internal_token", "")
    received = request.headers.get("x-internal-token", "")
    if not expected or not secrets.compare_digest(received, expected):
        raise Problem(401, "No autenticado", "El token de servicio no es válido.")
