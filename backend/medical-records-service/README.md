# MediCore Medical Records

Expediente, notas y autorización clínica. El recepcionista no lee contenido clínico. El administrador ve metadatos.

## Estado

Fase 4: expediente, entradas y concesiones. Con URL y `RABBITMQ_URL`, `records.access` concede lectura al médico de una cita confirmada o completada. Si el expediente aún no existe, el permiso queda pendiente.

| Ruta | Respuesta |
|---|---|
| `GET /health/live` | 200. |
| `GET /health/ready` | 503 sin URL. 200 si PostgreSQL responde. |

## Pruebas

```powershell
..\.venv\Scripts\python -m pytest
```

## Contenedor

Desde `backend/`: `docker build -f medical-records-service/Dockerfile .`

La imagen se construye desde la raíz con `docker compose up --build`.
