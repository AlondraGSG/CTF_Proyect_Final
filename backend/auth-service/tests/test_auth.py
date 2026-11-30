from fastapi.testclient import TestClient

ADMIN = "admin@medicore.example"
ADMIN_PASSWORD = "Medicore-Admin-Demo-2026"
DOCTOR = "elena.rios@medicore.example"
DOCTOR_PASSWORD = "Medicore-Doctor-Demo-2026"
RECEPTION = "recepcion@medicore.example"
RECEPTION_PASSWORD = "Medicore-Reception-Demo-2026"


def login(client: TestClient, email: str, password: str) -> dict[str, object]:
    response = client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200
    return response.json()


def bearer(token: object) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_login_y_me(client: TestClient) -> None:
    tokens = login(client, DOCTOR, DOCTOR_PASSWORD)
    response = client.get("/auth/me", headers=bearer(tokens["access_token"]))
    assert response.status_code == 200
    body = response.json()
    assert body["role"] == "DOCTOR"
    assert body["specialty"] == "Medicina familiar"
    assert "password" not in body


def test_contrasena_incorrecta_e_inactiva(client: TestClient) -> None:
    bad = client.post("/auth/login", data={"username": ADMIN, "password": "Medicore-mala-0000"})
    assert bad.status_code == 401
    assert bad.headers["content-type"].startswith("application/problem+json")

    admin = login(client, ADMIN, ADMIN_PASSWORD)
    users = client.get("/users", headers=bearer(admin["access_token"])).json()["items"]
    reception = next(item for item in users if item["email"] == RECEPTION)
    blocked = client.patch(
        f"/users/{reception['id']}",
        json={"status": "INACTIVE"},
        headers=bearer(admin["access_token"]),
    )
    assert blocked.status_code == 200
    denied = client.post(
        "/auth/login",
        data={"username": RECEPTION, "password": RECEPTION_PASSWORD},
    )
    assert denied.status_code == 403


def test_alta_publica_no_crea_administrador(client: TestClient) -> None:
    created = client.post(
        "/auth/signup",
        json={
            "email": "nueva.recepcion@gmail.com",
            "password": "Medicore-Alta-Demo-2026",
            "full_name": "Nueva Recepción",
            "role": "RECEPTIONIST",
        },
    )
    assert created.status_code == 201
    assert created.json()["role"] == "RECEPTIONIST"
    entered = login(client, "nueva.recepcion@gmail.com", "Medicore-Alta-Demo-2026")
    assert "access_token" in entered
    rejected = client.post(
        "/auth/signup",
        json={
            "email": "falso.admin@outlook.com",
            "password": "Medicore-Alta-Demo-2026",
            "full_name": "Falso Administrador",
            "role": "ADMIN",
        },
    )
    assert rejected.status_code == 422
    incomplete = client.post(
        "/auth/signup",
        json={
            "email": "medico.nuevo@gmail.com",
            "password": "Medicore-Alta-Demo-2026",
            "full_name": "Médico Sin Cédula",
            "role": "DOCTOR",
        },
    )
    assert incomplete.status_code == 422
    foreign = client.post(
        "/auth/signup",
        json={
            "email": "alguien@medicore.example",
            "password": "Medicore-Alta-Demo-2026",
            "full_name": "Dominio Ajeno",
            "role": "RECEPTIONIST",
        },
    )
    assert foreign.status_code == 422
    sequential = client.post(
        "/auth/signup",
        json={
            "email": "secuencia@gmail.com",
            "password": "Medicore-12-Demo",
            "full_name": "Clave Continua",
            "role": "RECEPTIONIST",
        },
    )
    assert sequential.status_code == 422


def test_registro_y_rol_propio(client: TestClient) -> None:
    admin = login(client, ADMIN, ADMIN_PASSWORD)
    headers = bearer(admin["access_token"])
    created = client.post(
        "/auth/register",
        json={
            "email": "nuevo.medico@gmail.com",
            "password": "Medicore-Nuevo-Demo-2026",
            "full_name": "Nuevo Médico",
            "role": "DOCTOR",
            "specialty": "Pediatría",
            "license_number": "MED-DEMO-0002",
        },
        headers=headers,
    )
    assert created.status_code == 201
    me = client.get("/auth/me", headers=headers).json()
    own_role = client.patch(
        f"/users/{me['id']}/role",
        json={"role": "RECEPTIONIST"},
        headers=headers,
    )
    assert own_role.status_code == 403

    doctor = login(client, DOCTOR, DOCTOR_PASSWORD)
    forbidden = client.post(
        "/auth/register",
        json={
            "email": "otra@outlook.com",
            "password": "Medicore-Otra-Demo-2026",
            "full_name": "Otra Cuenta",
            "role": "RECEPTIONIST",
        },
        headers=bearer(doctor["access_token"]),
    )
    assert forbidden.status_code == 403


def test_refresh_rota_y_detecta_reuso(client: TestClient) -> None:
    first = login(client, RECEPTION, RECEPTION_PASSWORD)
    rotated = client.post("/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert rotated.status_code == 200
    assert rotated.json()["refresh_token"] != first["refresh_token"]
    reused = client.post("/auth/refresh", json={"refresh_token": first["refresh_token"]})
    assert reused.status_code == 401
    after_reuse = client.post(
        "/auth/refresh",
        json={"refresh_token": rotated.json()["refresh_token"]},
    )
    assert after_reuse.status_code == 401


def test_logout_revoca_refresh(client: TestClient) -> None:
    tokens = login(client, ADMIN, ADMIN_PASSWORD)
    response = client.post(
        "/auth/logout",
        json={"refresh_token": tokens["refresh_token"]},
        headers=bearer(tokens["access_token"]),
    )
    assert response.status_code == 204
    refreshed = client.post("/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 401


def test_interno_exige_token_de_servicio(client: TestClient) -> None:
    doctor = login(client, DOCTOR, DOCTOR_PASSWORD)
    me = client.get("/auth/me", headers=bearer(doctor["access_token"])).json()
    hidden = client.get(f"/internal/users/{me['id']}")
    assert hidden.status_code == 401
    visible = client.get(
        f"/internal/users/{me['id']}",
        headers={"X-Internal-Token": "local-internal-token"},
    )
    assert visible.status_code == 200
    assert visible.json()["role"] == "DOCTOR"
    key = client.get(
        "/internal/public-key",
        headers={"X-Internal-Token": "local-internal-token"},
    )
    assert key.status_code == 200
    assert "BEGIN PUBLIC KEY" in key.text


def test_hash_argon_y_auditoria_sin_secreto(client: TestClient) -> None:
    password = "Medicore-mala-0000"
    bad = client.post("/auth/login", data={"username": ADMIN, "password": password})
    assert bad.status_code == 401
    failed = [item for item in client.app.state.store.audit if item.action == "login_failed"]
    assert failed
    assert all(password not in item.resource for item in failed)
    tokens = login(client, ADMIN, ADMIN_PASSWORD)
    stored = client.app.state.store.users[client.app.state.store.by_email[ADMIN]]
    assert stored.password_hash.startswith("$argon2")
    assert ADMIN_PASSWORD not in stored.password_hash
    assert any(item.action == "login" for item in client.app.state.store.audit)
    assert str(tokens["access_token"]) not in str(
        [(item.action, item.resource) for item in client.app.state.store.audit]
    )


def test_medico_actualiza_su_perfil(client: TestClient) -> None:
    doctor = login(client, DOCTOR, DOCTOR_PASSWORD)
    headers = bearer(doctor["access_token"])
    me = client.get("/auth/me", headers=headers).json()
    updated = client.patch(
        f"/users/{me['id']}",
        json={"specialty": "Medicina interna"},
        headers=headers,
    )
    assert updated.status_code == 200
    assert updated.json()["specialty"] == "Medicina interna"
    account = client.patch(
        f"/users/{me['id']}",
        json={"status": "INACTIVE"},
        headers=headers,
    )
    assert account.status_code == 403
