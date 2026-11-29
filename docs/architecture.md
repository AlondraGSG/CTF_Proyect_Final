# Arquitectura de MediCore

Estado: diseño aprobado al cerrar la fase 1 e iniciar la fase 2. Este documento describe decisiones, no un sistema ya construido. La implementación de negocio empieza en la fase 3.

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
| Caos | Chaos Mesh 2.8.8, compatible con Kubernetes 1.35 a 1.37. Los experimentos no se aplican al arrancar. |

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

## Contratos HTTP previstos

El prefijo público es `/api`. El servicio escucha la ruta sin ese prefijo. `/internal` existe solo en la red de Docker o del clúster.

| Prefijo público | Servicio |
|---|---|
| `/api/auth/`, `/api/users/` | Auth |
| `/api/patients/` | Patients |
| `/api/appointments/` | Appointments |
| `/api/medical-records/` | Medical Records |
| `/api/notifications/` | Notifications |

El detalle de cada ruta está en `docs/api-documentation.md`. Ninguna ruta de negocio está implementada.

## Eventos previstos

Exchange topic `medicore.events`.

| Evento | Publica | Consume |
|---|---|---|
| `patient.created`, `patient.updated` | Patients | Notifications y Appointments |
| `appointment.created`, `appointment.updated`, `appointment.cancelled` | Appointments | Notifications |
| `appointment.confirmed`, `appointment.completed` | Appointments | Notifications y Records |
| `medical_record.created` | Records | Notifications |

La carga útil lleva identificadores, estado y horario. No lleva notas clínicas. Cada consumidor registra `event_id` antes de aplicar el efecto. La cola de notificaciones tiene reintentos acotados y una dead-letter queue.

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
| PostgreSQL | 18.7, todavía no desplegado |
| Node.js | 26.13.1 LTS |
| React | 19.3.1 |
| TypeScript | 6.0.3. La 7.0.2 existe, y typescript-eslint 8.74 la rechaza. |
| Vite | 8.4.0 |
| Tailwind CSS | 4.3.5 |
| React Router | 7.18.7 |
| RabbitMQ | 4.4.1, todavía no desplegado |
| Nginx | 1.30 Alpine en la imagen del frontend |
| Minikube | 1.39.0, todavía no usado |
| Kubernetes | 1.37 |
| Chaos Mesh | 2.8.8 |
| Prometheus | 3.16.0 |
| Grafana OSS | 13.3.2 |
| Jaeger | 2.23.0 |
| OpenTelemetry Collector | 0.166.0 |

PostgreSQL 19 estaba en candidata de lanzamiento cuando se eligió la línea 18.7. SQLAlchemy se mantiene en la serie 2.0.

## Qué hay en el código hoy

Cada servicio expone la vida del proceso y declara que su base no está configurada. `backend/common` solo publica la versión `0.1.0`. El frontend muestra el logotipo y la paleta. Esa es toda la conducta ejecutable de la fase 2.
