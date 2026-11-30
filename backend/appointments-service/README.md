# MediCore Appointments

Agenda, disponibilidad, solapamiento y estados de la cita.

## Estado

Fase 4: las reglas de horario siguen en el dominio. Con URL, el solapamiento también lo garantiza la exclusión `appointments_doctor_no_overlap`. El outbox publica los cambios de cita y la cola `appointments.directory` actualiza nombre y código si el paciente cambia. Crear una cita sigue consultando Auth y Patients por HTTP. Sin esas URLs la validación responde 503.

| Ruta | Respuesta |
|---|---|
| `GET /health/live` | 200. |
| `GET /health/ready` | 503 sin URL. 200 si PostgreSQL responde. |

## Pruebas

```powershell
..\.venv\Scripts\python -m pytest
```

## Contenedor

Desde `backend/`: `docker build -f appointments-service/Dockerfile .`

La imagen se construye desde la raíz con `docker compose up --build`. El atajo de solo datos sigue en `infrastructure/docker/compose.data.yml`.
