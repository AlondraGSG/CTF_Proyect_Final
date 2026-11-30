"""Controles de la fase 8: la cuenta vigente y los logs sin texto clínico."""

import logging

import httpx
import pytest
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient

from medicore_common.platform import install, require_roles
from medicore_common.tokens import AccessClaims, generate_keypair, issue_access


def test_cuenta_revocada_rechaza_el_access(monkeypatch: pytest.MonkeyPatch) -> None:
    private, public = generate_keypair()
    app = FastAPI()
    install(app, "patients-service")
    app.state.public_key = public
    app.state.internal_token = "local-internal-token"
    app.state.auth_base_url = "http://auth"

    class Response:
        def __init__(self, status_code: int, body: dict[str, str]) -> None:
            self.status_code = status_code
            self._body = body

        def json(self) -> dict[str, str]:
            return self._body

    state = {"body": {"role": "RECEPTIONIST", "status": "ACTIVE"}}

    def fake_get(url: str, headers: dict[str, str], timeout: float) -> Response:
        assert url.endswith("/internal/users/usuario")
        assert headers["X-Internal-Token"] == "local-internal-token"
        return Response(200, state["body"])

    monkeypatch.setattr(httpx, "get", fake_get)

    @app.get("/patients")
    def patients(
        _: AccessClaims = Depends(require_roles("ADMIN", "RECEPTIONIST")),
    ) -> dict[str, str]:
        return {"status": "ok"}

    client = TestClient(app)
    token = issue_access(private, "usuario", "RECEPTIONIST")
    allowed = client.get("/patients", headers={"Authorization": f"Bearer {token}"})
    assert allowed.status_code == 200
    state["body"] = {"role": "DOCTOR", "status": "ACTIVE"}
    denied = client.get("/patients", headers={"Authorization": f"Bearer {token}"})
    assert denied.status_code == 401


def test_auth_caido_no_abre_la_operacion(monkeypatch: pytest.MonkeyPatch) -> None:
    private, public = generate_keypair()
    app = FastAPI()
    install(app, "records-service")
    app.state.public_key = public
    app.state.internal_token = "local-internal-token"
    app.state.auth_base_url = "http://auth"

    def fake_get(url: str, headers: dict[str, str], timeout: float) -> None:
        raise httpx.ConnectError("auth caído")

    monkeypatch.setattr(httpx, "get", fake_get)

    @app.get("/medical-records")
    def records(_: AccessClaims = Depends(require_roles("DOCTOR", "ADMIN"))) -> dict[str, str]:
        return {"status": "ok"}

    client = TestClient(app)
    token = issue_access(private, "usuario", "DOCTOR")
    denied = client.get("/medical-records", headers={"Authorization": f"Bearer {token}"})
    assert denied.status_code == 401


def test_log_de_acceso_no_copia_el_cuerpo(caplog: pytest.LogCaptureFixture) -> None:
    app = FastAPI()
    install(app, "records-service")

    @app.post("/medical-records/1/entries")
    def entries(body: dict[str, str]) -> dict[str, str]:
        return {"id": "1"}

    secret = "Nota-ficticia-que-no-debe-salir-en-el-log"
    password = "Medicore-Log-Demo-2026"
    with caplog.at_level(logging.INFO, logger="medicore"):
        response = TestClient(app).post(
            "/medical-records/1/entries",
            json={"note": secret, "password": password},
        )
    assert response.status_code == 200
    assert secret not in caplog.text
    assert password not in caplog.text
