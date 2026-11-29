# Contratos HTTP

Estado: diseño. Las rutas de esta página no están implementadas, salvo la salud de cada proceso.

## Salud, implementada

En cada servicio:

| Método | Ruta | Resultado en la fase 2 |
|---|---|---|
| GET | `/health/live` | 200 y `{"status": "ok", "service": "<nombre>"}` |
| GET | `/health/ready` | 503 y `checks.database = not_configured` |

## Auth, no implementado

| Método | Ruta | Acceso previsto |
|---|---|---|
| POST | `/auth/login` | Público. OAuth2 password flow. |
| POST | `/auth/refresh` | Cliente con refresh vigente. |
| POST | `/auth/logout` | Autenticado. Revoca el refresh. |
| GET | `/auth/me` | Autenticado. |
| POST | `/auth/register` | `ADMIN`. |
| PATCH | `/auth/password` | El propio usuario. |
| GET | `/users` | `ADMIN`. |
| GET | `/users/{id}` | `ADMIN` o el propio usuario. |
| PATCH | `/users/{id}` | `ADMIN` en la cuenta; el médico en su perfil. |
| PATCH | `/users/{id}/role` | `ADMIN` y solo sobre otra cuenta. |
| GET | `/internal/users/{id}` | Token de servicio. Nginx no la publica. |

## Patients, no implementado

`POST /patients`, `GET /patients`, `GET /patients/{id}`, `PUT /patients/{id}`, `PATCH /patients/{id}/status`, `GET /patients/search`.

Escritura prevista para `ADMIN` y `RECEPTIONIST`. Lectura administrativa para los tres roles. `GET /internal/patients/{id}` queda fuera del gateway.

## Appointments, no implementado

`POST /appointments`, `GET /appointments`, `GET /appointments/{id}`, `PUT /appointments/{id}`, `PATCH /appointments/{id}/cancel`, `PATCH /appointments/{id}/status`, `GET /appointments/availability`, `GET /appointments/doctor/{doctor_id}`, `GET /appointments/stats`.

## Medical Records, no implementado

`POST /medical-records`, `GET /medical-records`, `GET /medical-records/{id}`, `GET /medical-records/patient/{patient_id}`, `POST /medical-records/{id}/entries`, `GET /medical-records/{id}/entries`.

La lista de administrador devolverá metadatos. El cuerpo clínico exige una concesión vigente. `RECEPTIONIST` no tiene ruta de lectura clínica.

## Notifications, no implementado

`GET /notifications`, `GET /notifications/{id}`, `PATCH /notifications/{id}/read`. Cada persona ve sus propios avisos.

## Errores previstos

Las respuestas de error de negocio usarán `application/problem+json`. Los listados usarán `page` y `page_size`, con un máximo de 100. Ese formato todavía no está en el código.
