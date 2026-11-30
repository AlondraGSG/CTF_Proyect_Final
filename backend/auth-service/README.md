# MediCore Auth

Autenticación, usuarios, roles y perfil profesional del médico.

## Estado

Fase 4: con `AUTH_DATABASE_URL`, Alembic prepara `medicore_auth` y siembra los tres usuarios si la tabla está vacía. Sin esa URL, el estado sigue en memoria y se reinicia en las pruebas.

| Ruta | Respuesta |
|---|---|
| `GET /health/live` | 200. El proceso está en marcha. |
| `GET /health/ready` | 503 sin URL. 200 si PostgreSQL responde. |
| `POST /auth/login` y el resto de `docs/api-documentation.md` | Memoria o `medicore_auth`, según la URL. |

## Pruebas

Desde `backend/auth-service`, con el entorno virtual de `backend/.venv`:

```powershell
..\.venv\Scripts\python -m pytest
```

## Contenedor

El contexto de construcción es `backend/`:

```powershell
docker build -f auth-service/Dockerfile .
```

La imagen se construye desde la raíz con `docker compose up --build`.
