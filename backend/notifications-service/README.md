# MediCore Notifications

Avisos del tablero. No envía correo ni SMS.

## Estado

Fase 4: cada persona consulta y marca sus avisos. La cola `notifications.events` crea un aviso por destinatario. La pareja evento y destinatario no se duplica.

| Ruta | Respuesta |
|---|---|
| `GET /health/live` | 200. |
| `GET /health/ready` | 503 sin URL. 200 si PostgreSQL responde. |

## Pruebas

```powershell
..\.venv\Scripts\python -m pytest
```

## Contenedor

Desde `backend/`: `docker build -f notifications-service/Dockerfile .`

La imagen se construye desde la raíz con `docker compose up --build`.
