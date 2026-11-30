from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel

from medicore_common.platform import install
from medicore_common.problems import Problem
from medicore_common.redaction import redact
from medicore_common.telemetry import configure_telemetry
from medicore_common.tokens import decode_access, generate_keypair, issue_access


def test_redacta_secretos_y_texto_clinico() -> None:
    cleaned = redact(
        {
            "password": "secreto",
            "name": "Ana",
            "nested": {"refresh_token": "abc", "note": "texto"},
        }
    )
    assert cleaned == {
        "password": "[redacted]",
        "name": "Ana",
        "nested": {"refresh_token": "[redacted]", "note": "[redacted]"},
    }


def test_jwt_redondo_y_firma_ajena() -> None:
    private, public = generate_keypair()
    other, _other_public = generate_keypair()
    token = issue_access(private, "usuario", "DOCTOR", minutes=15)
    claims = decode_access(token, public)
    assert claims.sub == "usuario"
    assert claims.role == "DOCTOR"
    with pytest.raises(jwt.PyJWTError):
        decode_access(token, other.public_key())
    expired = jwt.encode(
        {
            "sub": "usuario",
            "role": "DOCTOR",
            "iat": datetime.now(UTC) - timedelta(hours=1),
            "exp": datetime.now(UTC) - timedelta(minutes=30),
            "jti": "jti",
            "iss": "medicore-auth",
            "aud": "medicore",
        },
        private,
        algorithm="RS256",
    )
    with pytest.raises(jwt.PyJWTError):
        decode_access(expired, public)


def test_problem_y_validacion_no_copian_el_cuerpo() -> None:
    app = FastAPI()
    install(app, "test-service")

    class Item(BaseModel):
        password: str

    @app.get("/falta")
    def falta() -> None:
        raise Problem(404, "No encontrado", "No está.")

    @app.post("/items")
    def items(body: Item) -> dict[str, str]:
        return {"password": body.password}

    client = TestClient(app, raise_server_exceptions=False)
    missing = client.get("/falta")
    assert missing.status_code == 404
    assert missing.headers["content-type"].startswith("application/problem+json")
    assert missing.json()["instance"] == "/falta"
    invalid = client.post("/items", json={})
    assert invalid.status_code == 422
    assert "input" not in invalid.json()


def test_telemetria_espera_al_collector(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OTEL_EXPORTER_OTLP_ENDPOINT", raising=False)
    configure_telemetry("auth-service")
