# Arquitectura de MediCore

Estado: diseño aprobado. La fase 4 persiste en PostgreSQL y publica eventos cuando las URLs están definidas. La frase siguiente describe el sistema completo, no un despliegue de la plataforma.

MediCore es una aplicación de demostración para las operaciones básicas de una clínica: usuarios, pacientes, citas y expedientes. Los datos son ficticios.

## Vista de ejecución

El navegador habla únicamente con Nginx. Nginx entrega el frontend y reparte las APIs. Cada microservicio tiene su propia base lógica, sus migraciones y su autorización. Una instancia PostgreSQL 18.7 aloja cinco bases y cinco roles. RabbitMQ transporta hechos ya confirmados. Prometheus, Grafana, OpenTelemetry y Jaeger observan y no participan en el negocio.

```mermaid
flowchart LR
  Browser[Navegador] --> Nginx[Nginx TLS]
  Nginx --> Web[Frontend React]
  Nginx --> Auth[Auth]
  Nginx --> Patients[Patients]
  Nginx --> Appts[Appointments]
  Nginx --> Records[Medical Records]
  Nginx --> Notes[Notifications]
  Auth --> DB1[(medicore_auth)]
  Patients --> DB2[(medicore_patients)]
  Appts --> DB3[(medicore_appointments)]
  Records --> DB4[(medicore_records)]
  Notes --> DB5[(medicore_notifications)]
  Appts -->|REST interno| Auth
  Appts -->|REST interno| Patients
  Records -->|REST interno| Auth
  Records -->|REST interno| Patients
  Patients --> MQ[RabbitMQ]
  Appts --> MQ
  Records --> MQ
  MQ --> Notes
  MQ --> Records
```

## Decisiones

| Tema | Decisión |
|---|---|
| Médicos | Perfil profesional dentro de Auth, con rol `DOCTOR`. No hay un sexto servicio. |
| Consulta remota | REST cuando la operación no puede confirmarse sin el dato. Eventos para avisar después. |
| Publicación | Outbox en la misma transacción que el cambio de negocio. |
| JWT | RS256. La clave privada vive solo en Auth. Access de 15 minutos. Refresh opaco de 7 días, hasheado y de un solo uso. |
| Texto clínico | Solo en Medical Records. Eventos y notificaciones llevan identificadores y un aviso administrativo. |
| Administrador | Ve metadatos del expediente. No recibe notas, síntomas ni diagnósticos por ser administrador. |
| Recepcionista | Gestiona pacientes y citas. No lee contenido clínico. |
| Médico | Lee y escribe expedientes de los que es responsable, de pacientes con cita confirmada o completada, o con una concesión expresa. |
| TLS | El navegador entra por HTTPS en Nginx. Entre contenedores, HTTP en la red interna. |
| Python | 3.14, alineado con el intérprete local. FastAPI 0.165 exige Python 3.11 o superior. |
| Orquestación local | Docker Compose en la fase 7. Minikube 1.39 con Kubernetes 1.37 en la fase 9. |
| Caos | Chaos Mesh 2.8.8 instalado en el Minikube local, namespace `chaos-mesh`. Los experimentos no se aplican al arrancar. |

## Servicios

| Servicio | Base | Responsabilidad |
|---|---|---|
| Auth | `medicore_auth` | Identidad, Argon2, JWT, roles y perfil del médico. |
| Patients | `medicore_patients` | Paciente ficticio, búsqueda y estado activo o inactivo. |
| Appointments | `medicore_appointments` | Agenda, solapamiento y estados de la cita. |
| Medical Records | `medicore_records` | Expediente, notas, síntomas, diagnósticos redactados y acceso. |
| Notifications | `medicore_notifications` | Consumo de eventos, avisos del dashboard e idempotencia. |

No hay llaves foráneas entre bases. Un servicio que necesita un dato de otro lo pide por REST o lo recibe en un evento.

## Datos

Todas las marcas de tiempo se guardan en `timestamptz` UTC. La clínica de demostración se presenta en `America/Mexico_City`. Los identificadores son UUID de PostgreSQL.

La agenda usa bloques de 30 minutos, de lunes a viernes, entre las 08:00 y las 18:00. Una restricción de exclusión `btree_gist` impide dos citas activas del mismo médico en horarios solapados.

Estados de cita: `PENDING`, `CONFIRMED`, `COMPLETED`, `CANCELLED`.

## Contratos HTTP

El prefijo público es `/api`. El servicio escucha la ruta sin ese prefijo. `/internal` existe solo en la red de Docker o del clúster.

| Prefijo público | Servicio |
|---|---|
| `/api/auth/`, `/api/users/` | Auth |
| `/api/patients/` | Patients |
| `/api/appointments/` | Appointments |
| `/api/medical-records/` | Medical Records |
| `/api/notifications/` | Notifications |

El detalle de cada ruta está en `docs/api-documentation.md`. Sin URL de base responden en memoria. Con URL, Alembic aplica la revisión `001` y el estado queda en PostgreSQL.

## Eventos

Exchange topic `medicore.events`.

| Evento | Publica | Consume |
|---|---|---|
| `patient.created`, `patient.updated` | Patients | Notifications y Appointments |
| `appointment.created`, `appointment.updated`, `appointment.cancelled` | Appointments | Notifications |
| `appointment.confirmed`, `appointment.completed` | Appointments | Notifications y Records |
| `medical_record.created` | Records | Notifications |

La carga útil lleva identificadores, estado, horario y `recipient_ids`. No lleva notas clínicas. El cambio de negocio y la fila outbox se confirman en la misma transacción. El relay publica después. Un `event_id` repetido no vuelve a aplicar el efecto. Cada cola tiene tres reintentos y una dead-letter en `medicore.events.dlx`. Las colas son `notifications.events`, `records.access` y `appointments.directory`.

## Versiones fijadas

| Componente | Versión |
|---|---|
| Python | 3.14 |
| FastAPI | 0.165.0 |
| Pydantic | 2.14.4 |
| SQLAlchemy | 2.0.58 |
| Alembic | 1.20.1 |
| psycopg | 3.3.9 |
| PyJWT | 2.15.1 |
| argon2-cffi | 25.1.0 |
| PostgreSQL | 18.7, en `docker-compose.yml` y en `compose.data.yml` |
| Node.js | 26.13.1 LTS |
| React | 19.3.1 |
| TypeScript | 6.0.3. La 7.0.2 existe, y typescript-eslint 8.74 la rechaza. |
| Vite | 8.4.0 |
| Tailwind CSS | 4.3.5 |
| React Router | 7.18.7 |
| RabbitMQ | 4.4.1, en `docker-compose.yml` y en `compose.data.yml` |
| Nginx | 1.30 Alpine en la imagen del frontend |
| Minikube | 1.39.0, clúster local con Kubernetes 1.37.0 |
| Kubernetes | 1.37 |
| Chaos Mesh | 2.8.8 |
| Prometheus | 3.16.0 |
| Grafana OSS | 13.3.2 |
| Jaeger | 2.23.0 |
| OpenTelemetry Collector | 0.166.0 |

PostgreSQL 19 estaba en candidata de lanzamiento cuando se eligió la línea 18.7. SQLAlchemy se mantiene en la serie 2.0.

## Qué hay en el código hoy

Los cinco servicios responden sus rutas de negocio y vuelven a comprobar el rol en cada llamada. Auth firma con RS256 y guarda el refresh hasheado. El resto verifica con la clave pública. Citas y expedientes consultan a Auth y Patients por HTTP cuando `AUTH_BASE_URL` y `PATIENTS_BASE_URL` están definidas.

Sin `*_DATABASE_URL` el estado sigue en memoria y `GET /health/ready` responde 503 con `checks.database = not_configured`. Con la URL, ready consulta `SELECT 1`. Los hilos de relay y de consumo arrancan solo si además existe `RABBITMQ_URL`. Los logs JSON salen por la salida estándar y omiten contraseñas, tokens y texto clínico. En Minikube, `OTEL_EXPORTER_OTLP_ENDPOINT` apunta al collector y las trazas llegan a Jaeger. Prometheus guarda las métricas de spans y de cAdvisor. Grafana muestra el tablero MediCore. Compose no arranca ese stack.

El navegador entra por el Nginx del Compose. Ese gateway reenvía la interfaz al contenedor del frontend y `/api` a los cinco servicios. Con `AUTH_BASE_URL`, la operación vuelve a leer el rol en Auth. `scripts/dev-gateway.ps1` y Vite en el puerto 5173 quedan como atajos de desarrollo.
