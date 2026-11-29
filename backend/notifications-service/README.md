# MediCore Notifications

Avisos internos producidos por eventos del sistema.

## Estado

Fase 2: aplicación FastAPI mínima.

| Ruta | Respuesta actual |
|---|---|
| `GET /health/live` | 200. El proceso está en marcha. |
| `GET /health/ready` | 503. PostgreSQL todavía no está conectado. |

No hay endpoints de negocio, modelos ni autenticación. Llegan en las fases 3 y 4.

## Pruebas

Desde `backend/notifications-service`, con el entorno virtual de `backend/.venv` creado:

```powershell
..\.venv\Scripts\python -m pytest
```

## Contenedor

El `Dockerfile` corresponde a este esqueleto. Su construcción se valida en la fase 7, junto con Docker Compose.
