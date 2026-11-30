# MediCore Patients

Registro administrativo del paciente ficticio. No guarda citas ni texto clínico.

## Estado

Fase 4: alta, consulta, búsqueda, edición y estado. El código `PAC-#####` sale de una secuencia de Postgres cuando hay URL. El alta y la edición dejan `patient.created` o `patient.updated` en el outbox.

| Ruta | Respuesta |
|---|---|
| `GET /health/live` | 200. |
| `GET /health/ready` | 503 sin URL. 200 si PostgreSQL responde. |
| Rutas de `docs/api-documentation.md` | Memoria o `medicore_patients`, según la URL. |

## Pruebas

```powershell
..\.venv\Scripts\python -m pytest
```

## Contenedor

Desde `backend/`: `docker build -f patients-service/Dockerfile .`

La imagen se construye desde la raíz con `docker compose up --build`.
