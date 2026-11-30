# Contratos HTTP

Estado: las rutas de la fase 3 siguen igual. Sin URL de base, el proceso usa memoria y `GET /health/ready` responde 503. Con la URL del servicio, los datos quedan en PostgreSQL y ready responde 200 si `SELECT 1` funciona.

El servicio escucha la ruta sin el prefijo `/api`. Nginx, en la fase 6, añadirá ese prefijo y no publicará `/internal`.

## Salud

En cada servicio:

| Método | Ruta | Resultado |
|---|---|---|
| GET | `/health/live` | 200 y `{"status": "ok", "service": "<nombre>"}` |
| GET | `/health/ready` | 503 y `storage=memory` sin URL. 200 y `storage=postgresql` si la base responde. |

## Auth

| Método | Ruta | Acceso |
|---|---|---|
| POST | `/auth/login` | Público. Formulario OAuth2 `username` y `password`. |
| POST | `/auth/refresh` | Cliente con refresh vigente. El token rota y el anterior queda inválido. |
| POST | `/auth/logout` | Autenticado. Revoca el refresh enviado. |
| GET | `/auth/me` | Autenticado. |
| POST | `/auth/signup` | Público. Correo de un dominio oficial (Gmail, Outlook, Hotmail, Yahoo, iCloud y equivalentes). Contraseña de 8 a 128 caracteres, con minúscula, mayúscula, número, carácter especial y sin dígitos seguidos. Solo `DOCTOR` o `RECEPTIONIST`. Un médico exige especialidad y cédula ficticia. No crea `ADMIN`. |
| POST | `/auth/register` | `ADMIN`. Mismas reglas de correo y contraseña. Puede crear los tres roles, incluido otro administrador. |
| PATCH | `/auth/password` | El propio usuario. |
| GET | `/users` | `ADMIN`. |
| GET | `/users/{id}` | `ADMIN` o el propio usuario. |
| PATCH | `/users/{id}` | `ADMIN` en la cuenta; el médico en su perfil. |
| PATCH | `/users/{id}/role` | `ADMIN` y solo sobre otra cuenta. |
| GET | `/internal/users/{id}` | Token de servicio. |
| GET | `/internal/public-key` | Token de servicio. PEM público para los demás procesos. |

Usuarios de demostración, si el entorno no los cambia: `admin@medicore.example`, `elena.rios@medicore.example` y `recepcion@medicore.example`. Las contraseñas están en `.env.example`.

## Patients

`POST /patients`, `GET /patients`, `GET /patients/{id}`, `PUT /patients/{id}`, `PATCH /patients/{id}/status`, `GET /patients/search`.

Escritura: `ADMIN` y `RECEPTIONIST`. Lectura: los tres roles. `GET /internal/patients/{id}` queda fuera del gateway y exige el token de servicio. El código `PAC-#####` lo asigna el servicio.

## Appointments

`POST /appointments`, `GET /appointments`, `GET /appointments/{id}`, `PUT /appointments/{id}`, `PATCH /appointments/{id}/cancel`, `PATCH /appointments/{id}/status`, `GET /appointments/availability`, `GET /appointments/doctor/{doctor_id}`, `GET /appointments/stats`.

Recepción y administración gestionan la agenda. El médico consulta y actualiza las suyas. Alta y cambio de horario exigen un médico activo y un paciente activo. Sin `AUTH_BASE_URL` y `PATIENTS_BASE_URL`, esa validación responde 503.

La agenda abre de lunes a viernes, de 08:00 a 18:00 en `America/Mexico_City`, en bloques de 30 minutos. Dos citas activas del mismo médico no pueden solaparse. `CANCELLED` libera el horario. La cancelación usa su propia ruta. `PATCH .../status` acepta `CONFIRMED` y `COMPLETED` según el estado actual.

## Medical Records

`POST /medical-records`, `GET /medical-records`, `GET /medical-records/{id}`, `GET /medical-records/patient/{patient_id}`, `POST /medical-records/{id}/entries`, `GET /medical-records/{id}/entries`.

La lista y el detalle de administrador devuelven metadatos. El cuerpo clínico exige una concesión vigente. `RECEPTIONIST` no tiene lectura clínica. Quien crea el expediente queda con escritura. Una concesión `READ` no permite añadir notas.

La cita confirmada o completada también llega por `records.access`. Estas rutas siguen disponibles:

| Método | Ruta | Uso |
|---|---|---|
| POST | `/medical-records/{id}/access` | El responsable o un administrador concede `READ` o `WRITE` a otro médico activo. |
| POST | `/internal/record-access` | Proyección de una cita confirmada o completada. Si el expediente aún no existe, queda pendiente y se aplica al crearlo. |

## Notifications

`GET /notifications`, `GET /notifications/{id}`, `PATCH /notifications/{id}/read`. Cada persona ve sus propios avisos.

`POST /internal/notifications` y el consumidor de `notifications.events` registran el aviso. La pareja `event_id` y destinatario no se duplica. Un cuerpo con campos de nota, síntoma o diagnóstico se rechaza.

## Errores y listados

Los errores de negocio usan `application/problem+json` con `type`, `title`, `status`, `detail` e `instance`. La validación añade `errors` con ubicación y mensaje, sin devolver el cuerpo recibido. Los listados usan `page` y `page_size`, con un máximo de 100, y responden `items`, `page`, `page_size` y `total`.
