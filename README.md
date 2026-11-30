# Medicore - Sistema de Gestión Médica

## Índice

 1. [Descripción del Proyecto](#-descripción-del-proyecto)

 2. [Problemática y Justificación](#-problemática-y-justificación)

 3. [Arquitectura del Sistema](#-arquitectura-del-sistema)

 4. [Stack Tecnológico](#-stack-tecnológico)

 5. [Estructura del Repositorio](#-estructura-del-repositorio)

 6. [Requisitos Previos](#-requisitos-previos)

 7. [Guía de Instalación y Despliegue (Minikube)](#-guía-de-instalación-y-despliegue-minikube)

 8. [Accesos y Cuentas de Demostración](#-accesos-y-cuentas-de-demostración)

 9. [Endpoints Principales](#-endpoints-principales)

10. [Seguridad y Control de Acceso](#-seguridad-y-control-de-acceso)

11. [Observabilidad y Monitoreo](#-observabilidad-y-monitoreo)

12. [Pruebas Automatizadas y Chaos Engineering](#-pruebas-automatizadas-y-chaos-engineering)

13. [Galería y Evidencias de Ejecución](#-galería-y-evidencias-de-ejecución)

14. [Solución de Problemas Comunes](#-solución-de-problemas-comunes)

15. [Aviso Legal y Académico](#-aviso-legal-y-académico)

## Descripción del Proyecto

**MediCore** es una plataforma web desarrollada para administrar las operaciones fundamentales de una clínica médica: gestión de usuarios, registro, consulta de pacientes, agenda de citas médicas, expedientes clínicos y notificaciones en tiempo real.

El sistema fue concebido como un proyecto de Computación Tolerante a Fallas, demostrando cómo desacoplar responsabilidades mediante 5 microservicios independientes que se comunican tanto de forma síncrona (API REST) como asíncrona (eventos con RabbitMQ), orquestados en un clúster de Kubernetes (Minikube) con recuperación automática ante caídas, trazabilidad distribuida y monitoreo continuo.

## Problemática y Justificación

En entornos clínicos, los sistemas monolíticos tradicionales presentan un punto único de fallo, si el módulo de notificaciones o reportes colapsa, toda la operación médica (consultas, registro de pacientes o agenda) se detiene por completo.

**MediCore resuelve esta problemática mediante:**

* **Aislamiento de fallos (Bulkhead & Database per Service):** Cada microservicio posee su propia base de datos lógica en PostgreSQL y su propio contenedor. Si un servicio secundario falla, los servicios críticos continúan operando sin interrupciones.

* **Desacoplamiento asíncrono:** El procesamiento de notificaciones se gestiona mediante colas independientes, reintentos controlados y Dead Letter Queues (DLQ) en RabbitMQ, evitando la pérdida de eventos ante interrupciones temporales.

* **Autorrecuperación (Self-healing):** Mediante Liveness/Readiness Probes y controladores de réplicas en Kubernetes, el clúster detecta fallos y reinicia o reemplaza automáticamente cualquier contenedor afectado sin intervención manual.

## Arquitectura del Sistema

El tráfico externo ingresa a través de Nginx (API Gateway), que actúa como punto único de entrada y enruta las solicitudes hacia el frontend o hacia el microservicio correspondiente.

```
flowchart TD
    Client["Navegador Web (React + TypeScript)"] --> Gateway["Nginx API Gateway (:8080)"]

    Gateway -->|/api/auth & /api/users| Auth["Auth Service (FastAPI)"]
    Gateway -->|/api/patients| Patients["Patients Service (FastAPI)"]
    Gateway -->|/api/appointments| Appointments["Appointments Service (FastAPI)"]
    Gateway -->|/api/medical-records| Records["Medical Records Service (FastAPI)"]
    Gateway -->|/api/notifications| Notifications["Notifications Service (FastAPI)"]

    Auth --> DB1[("PostgreSQL: medicore_auth")]
    Patients --> DB2[("PostgreSQL: medicore_patients")]
    Appointments --> DB3[("PostgreSQL: medicore_appointments")]
    Records --> DB4[("PostgreSQL: medicore_records")]
    Notifications --> DB5[("PostgreSQL: medicore_notifications")]

    Patients -.->|Eventos| MQ[["RabbitMQ (AMQP)"]]
    Appointments -.->|Eventos| MQ
    Records -.->|Eventos| MQ
    MQ -.->|Consumo Idempotente + DLQ| Notifications

    subgraph Observabilidad
        Prom["Prometheus"]
        Graf["Grafana"]
        Jaeg["Jaeger (OpenTelemetry)"]
    end

```

### Microservicios Implementados

1. **Auth Service:** Gestión de identidad, inicio y cierre de sesión, renovación de tokens JWT, hash de contraseñas con Argon2 y control de roles (`ADMIN`, `DOCTOR`, `RECEPTIONIST`).

2. **Patients Service:** Registro, consulta, búsqueda paginada y actualización del estado administrativo de pacientes.

3. **Appointments Service:** Programación y gestión de citas médicas con validación de disponibilidad por médico, control de concurrencia para evitar duplicados y publicación de eventos.

4. **Medical Records Service:** Gestión de expedientes clínicos, registro de síntomas, notas de consulta y diagnósticos con auditoría y restricciones estrictas de privacidad.

5. **Notifications Service:** Consumidor asíncrono de eventos (`patient.created`, `appointment.created`, `appointment.updated`, `appointment.cancelled`, `medical_record.created`) con invariabilidad, reintentos controlados y Dead Letter Queues.

## Stack Tecnológico
____________________________________________________________________________________________________________________
| Capa                               | Tecnologías                                                                 | 
| ---------------------------------- | --------------------------------------------------------------------------- | 
| **Frontend**                       | React, TypeScript, Vite, Tailwind CSS, React Router, Axios, Recharts        | 
| **Backend**                        | Python, FastAPI, SQLAlchemy, Pydantic, Alembic, Pytest                      | 
| **Bases de Datos y Mensajería**    | PostgreSQL (patrón Database per Service), Adminer, RabbitMQ                 | 
| **Infraestructura y Orquestación** | Docker, Docker Compose, Kubernetes, Minikube (`v1.37.0`), Nginx API Gateway | 
| **Seguridad**                      | OAuth2 Password Flow, JWT, RBAC, Argon2, Kubernetes Secrets, TLS/HTTPS      | 
| **Observabilidad**                 | Prometheus, Grafana, OpenTelemetry, Jaeger, Logs estructurados en JSON      | 
| **CI/CD y Resiliencia**            | GitHub Actions, GitHub Container Registry (GHCR), Chaos Mesh                | 
____________________________________________________________________________________________________________________

## Estructura del Repositorio

```
medicore/
├── frontend/                    # Aplicación web SPA (React + TypeScript + Tailwind)
│   └── public/assets/brand/     # Logotipo oficial y variantes visuales de MediCore
├── backend/
│   ├── auth-service/            # Microservicio de autenticación y usuarios
│   ├── patients-service/        # Microservicio de gestión de pacientes
│   ├── appointments-service/    # Microservicio de agenda y citas
│   ├── medical-records-service/ # Microservicio de expedientes clínicos
│   └── notifications-service/   # Microservicio consumidor de eventos RabbitMQ
├── infrastructure/
│   ├── docker/                  # Configuraciones de contenedores
│   ├── nginx/                   # Configuración del API Gateway y enrutamiento
│   ├── kubernetes/              # Manifiestos YAML (Deployments, Services, HPA, PVC, Secrets)
│   └── monitoring/              # Dashboards de Grafana, Prometheus y Jaeger
├── tests/                       # Pruebas de integración y End-to-End (E2E)
├── docs/                        # Documentación técnica y capturas de evidencia
├── presentation/                # Presentación académica del proyecto
├── .github/workflows/           # Pipelines de CI/CD en GitHub Actions
└── docker-compose.yml           # Orquestación alternativa local con Docker Compose

```

## Requisitos Previos

* **Sistema Operativo:** Windows 10/11 con WSL2 habilitado (o Linux / macOS).

* **Motor de Contenedores:** Docker Desktop en ejecución.

* **Orquestación:** `kubectl` y `Minikube` (probado con Kubernetes `v1.37.0`).

* **Terminal:** PowerShell (Windows) o Bash (Linux/macOS).

* **Recursos recomendados:** Mínimo 8 GB de RAM libre (16 GB recomendado para ejecutar todos los microservicios y herramientas de observabilidad simultáneamente).

## Guía de Instalación y Despliegue (Minikube)

### 1. Iniciar el Clúster y Verificar Pods

Abre **Docker Desktop**, abre una terminal **PowerShell** en la carpeta raíz del proyecto y ejecuta:


* Ir al directorio del proyecto
cd C:\Users\CTF\OneDrive\Escritorio\medicore
<img width="507" height="105" alt="image" src="https://github.com/user-attachments/assets/5efb07c9-911d-42c6-913d-5a92c24460dc" />

* Iniciar el clúster de Minikube con driver Docker
minikube start --driver=docker --kubernetes-version=v1.37.0
<img width="1097" height="420" alt="image" src="https://github.com/user-attachments/assets/b7d19d75-d4db-4eda-813e-c9a90d37529b" />

* Verificar que todos los pods estén listos (1/1 Running)
kubectl get pods -n medicore
<img width="862" height="662" alt="image" src="https://github.com/user-attachments/assets/a131f2be-1081-4f87-b015-bf50904c0764" />

* esperar automáticamente hasta que todos estén listos:
kubectl wait --for=condition=ready pod --all -n medicore --timeout=180s
<img width="1131" height="326" alt="image" src="https://github.com/user-attachments/assets/399ed265-73a7-4f86-8e36-e3df5016ae9a" />



### 2. Exponer los Servicios (Port-Forward)

Una vez que todos los pods aparezcan en estado `Running`, ejecuta el siguiente bloque en PowerShell para habilitar el acceso local y en red (`0.0.0.0`) mediante ventanas minimizadas:

```
minikube start --driver=docker --kubernetes-version=v1.37.0
kubectl wait --for=condition=ready pod --all -n medicore --timeout=180s
@(
  "svc/gateway 8080:8080",
  "svc/grafana 3000:3000",
  "svc/jaeger 16686:16686",
  "svc/prometheus 9090:9090",
  "svc/adminer 8081:8080",
  "svc/rabbitmq 15672:15672",
  "svc/postgres 5432:5432"
) | ForEach-Object {
  $partes = -split $_
  Start-Process kubectl -WindowStyle Minimized -ArgumentList @(
    "port-forward", "--address", "0.0.0.0", "-n", "medicore", $partes[0], $partes[1]
  )
}

```
<img width="1100" height="971" alt="image" src="https://github.com/user-attachments/assets/313cff3f-226b-4954-be02-930329fb487c" />


> **Nota:** Si necesitas acceder desde otro dispositivo conectado a la misma red local, consulta tu dirección IPv4 ejecutando `Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias ETH` (ejemplo en laboratorio: `192.168.1.8`) o utiliza `localhost` en tu misma máquina.
<img width="896" height="918" alt="image" src="https://github.com/user-attachments/assets/af94d6af-4e66-45c5-9fb1-cc8c5be00f20" />
> **Nota2:** si se apaga todo el sistema, falla el internet, etc,... hay que volver a verificar la direccion ip, ya que esta si no es estable puede cambiar y es necesario para poder iniciar los servicios.

### 3. Apagado Limpio del Clúster

Al finalizar las pruebas o demostración, cierra los túneles de red y detén Minikube para liberar memoria RAM:

```
# Cerrar procesos de port-forward activos
Get-CimInstance Win32_Process -Filter "Name = 'kubectl.exe'" |
  Where-Object { $_.CommandLine -like "*port-forward*" } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force }

# Apagar el clúster de Minikube
minikube stop

# Comprobar que esté apagado
minikube status

```

### Alternativa Rápida con Docker Compose

Si deseas levantar todo el entorno sin Kubernetes:

```
docker compose up --build -d

```

## Accesos y Cuentas de Demostración

### Cuentas de la Aplicación Clínica

Todas las cuentas utilizan datos ficticios pre-cargados para validar los permisos por rol:
____________________________________________________________________________________________________________________________________________
| Rol               | Correo Electrónico              | Permisos Principales                                                               | 
| ----------------- | ------------------------------- | ---------------------------------------------------------------------------------- | 
| **Administrador** | `admin@medicore.example`        | Gestión completa de usuarios, roles, administración clínica y métricas.            | 
| **Médico**        | `elena.rios@medicore.example`   | Consulta de agenda propia, pacientes asignados y registro de expedientes clínicos. | 
| **Recepción**     | `recepcion@medicore.example`    | Registro de pacientes y gestión de citas (sin acceso a expedientes clínicos).      | 
____________________________________________________________________________________________________________________________________________

### URLs de Servicios e Infraestructura

*(Sustituye `localhost` por tu IP local, por ejemplo `192.168.1.8`, si accedes desde otro equipo en red)*
_________________________________________________________________________________________________________________________________
| Servicio                     | URL de Acceso             | Usuario                             | Contraseña                   | 
| ---------------------------- | ------------------------- | ----------------------------------- | ---------------------------- | 
| **Aplicación Web (Clínica)** | `http://localhost:8080/`  | *(Ver cuentas de demostración)*     | *(Configurada en entorno)*   | 
| **Grafana (Dashboards)**     | `http://localhost:3000/`  | `admin`                             | `Medicore-Grafana-Demo-2026` | 
| **Jaeger (Trazas)**          | `http://localhost:16686/` | *Sin autenticación*                 | —                            | 
| **Prometheus (Métricas)**    | `http://localhost:9090/`  | *Sin autenticación*                 | —                            | 
| **RabbitMQ (Colas)**         | `http://localhost:15672/` | `medicore`                          | `local-rabbit-password`      | 
| **Adminer (Gestor BD)**      | `http://localhost:8081/`  | `postgres` *(Servidor: `postgres`)* | `local-demo-password`        | 
_________________________________________________________________________________________________________________________________

### Credenciales de Bases de Datos (PostgreSQL - Puerto `5432`)

* **Superusuario general:** `postgres` / `local-demo-password`

* **Bases de datos independientes por microservicio:**

  * `medicore_auth` → Usuario: `medicore_auth` | Contraseña: `local-auth-password`

  * `medicore_patients` → Usuario: `medicore_patients` | Contraseña: `local-patients-password`

  * `medicore_appointments` → Usuario: `medicore_appointments` | Contraseña: `local-appointments-password`

  * `medicore_records` → Usuario: `medicore_records` | Contraseña: `local-records-password`

  * `medicore_notifications` → Usuario: `medicore_notifications` | Contraseña: `local-notifications-password`

## Endpoints Principales

Todas las peticiones externas pasan a través del API Gateway en `/api/...`:

* **Auth & Users (`/api/auth`, `/api/users`):**

  * `POST /api/auth/login` — Inicio de sesión y emisión de tokens JWT.

  * `POST /api/auth/refresh` — Renovación segura del token de acceso.

  * `POST /api/auth/logout` — Cierre de sesión.

  * `GET /api/auth/me` — Consulta del perfil autenticado.

  * `PATCH /api/users/{id}/role` — Cambio de rol de usuario (solo `ADMIN`).

* **Patients (`/api/patients`):**

  * `POST /api/patients` — Registrar nuevo paciente.

  * `GET /api/patients` y `GET /api/patients/search` — Listado paginado y búsqueda por nombre o identificador.

  * `PATCH /api/patients/{id}/status` — Activar o desactivar expediente administrativo.

* **Appointments (`/api/appointments`):**

  * `POST /api/appointments` — Crear cita médica (valida disponibilidad y publica evento).

  * `GET /api/appointments/availability` — Consultar disponibilidad de horarios por médico.

  * `PATCH /api/appointments/{id}/cancel` — Cancelar cita existente.

* **Medical Records (`/api/medical-records`):**

  * `POST /api/medical-records` — Crear expediente clínico.

  * `GET /api/medical-records/patient/{patient_id}` — Consultar historial clínico por paciente.

  * `POST /api/medical-records/{id}/entries` — Registrar notas de consulta, síntomas y diagnóstico.

* **Notifications (`/api/notifications`):**

  * `GET /api/notifications` — Listar notificaciones generadas por eventos del sistema.

  * `PATCH /api/notifications/{id}/read` — Marcar notificación como leída.

## Seguridad y Control de Acceso

* **Cifrado de contraseñas:** Uso de Argon2 para el hashing seguro de contraseñas; nunca se almacenan en texto plano.

* **Autenticación Stateless:** Implementación de OAuth2 Password Flow con tokens JWT de corta duración y renovación segura.

* **Control de Acceso Basado en Roles (RBAC):** Validación estricta en cada microservicio (principio de Zero Trust interno; los usuarios con rol `RECEPTIONIST` tienen denegado el acceso a información clínica confidencial).

* **Auditoría y Logs Sanitizados:** Registro de operaciones sensibles y sanitización automática para evitar que contraseñas, tokens o datos clínicos se expongan en los logs JSON.

## Observabilidad y Monitoreo

MediCore integra los tres pilares de la observabilidad para diagnosticar fallos y cuellos de botella en tiempo real:

1. **Métricas (Prometheus + Grafana):** Monitoreo de peticiones por segundo (RPS), latencia de respuesta, tasa de errores HTTP (4xx/5xx) y consumo de CPU/Memoria por contenedor.

2. **Trazabilidad Distribuida (OpenTelemetry + Jaeger):** Seguimiento completo del ciclo de vida de una solicitud desde el API Gateway a través de los microservicios y colas de mensajes.

3. **Logs Estructurados:** Salida estandarizada en formato JSON por cada servicio para facilitar la correlación de eventos.

## Pruebas Automatizadas y Chaos Engineering

### Pruebas Automatizadas

Cada microservicio incluye su propia suite de pruebas unitarias y de integración desarrolladas con `pytest`:

```
# Ejecutar pruebas dentro de un contenedor en ejecución
kubectl exec -it <nombre-del-pod> -n medicore -- pytest

```

### Experimentos de Tolerancia a Fallas (Chaos Mesh)

Para validar la resiliencia del sistema en laboratorio local, se ejecutaron escenarios controlados mediante Chaos Mesh:

1. **Eliminación de un Pod (Pod Kill):** Terminación abrupta de instancias (por ejemplo, `appointments-service` o `notifications-service`) midiendo el tiempo de detección y recreación automática por Kubernetes (`ReplicaSet`), comprobando que RabbitMQ retiene los mensajes en cola hasta que el consumidor vuelve a estar disponible.

2. **Inyección de Latencia de Red:** Simulación de retrasos entre servicios para verificar la configuración de *timeouts* en Nginx y evitar bloqueos en cascada.

3. **Caída Temporal de Servicio:** Verificación de degradación elegante en la interfaz web mediante mensajes informativos al usuario sin afectar los módulos independientes.

## Galería y Evidencias de Ejecución
### 0.Ip sin modificar/o anterior (que no funciona y se tiene que cambiar por el funcional)
<img width="1067" height="791" alt="image" src="https://github.com/user-attachments/assets/55b55896-9610-4747-ada4-8c4a6442c4f5" />

### 1. Interfaz Clínica (Login y Dashboard Principal)

Pantalla de Inicio de Sesión 
<img width="1917" height="1012" alt="image" src="https://github.com/user-attachments/assets/1566fffe-c353-4c7f-8c82-c24f6eab7f8a" />

<img width="1917" height="1010" alt="image" src="https://github.com/user-attachments/assets/f234d97e-bd31-493f-933f-818d817d2c5f" />


Dashboard General y Métricas 
<img width="1917" height="1020" alt="image" src="https://github.com/user-attachments/assets/7917941f-ecae-487b-8bc2-3237cec60cfe" />

### 2. Gestión de:
Opcion administrador:
Medico
<img width="1917" height="598" alt="image" src="https://github.com/user-attachments/assets/9b9239ce-a3d5-4734-a713-b3ad5ff22814" />

Pacientes
<img width="1917" height="593" alt="image" src="https://github.com/user-attachments/assets/ef93b7a3-ed5f-4a06-a1d6-bc47508ebe92" />

Agenda de Citas Médicas
<img width="1917" height="585" alt="image" src="https://github.com/user-attachments/assets/49b856bb-fad8-4af4-8f93-4bf357da3194" />

Expediente Clínico (Vista Médico)
<img width="1917" height="588" alt="image" src="https://github.com/user-attachments/assets/a11b39a1-d688-4806-a1b9-4774ddfad307" />

Avisos
<img width="1917" height="687" alt="image" src="https://github.com/user-attachments/assets/97c48054-7bdf-4bf8-afc5-73ab4ccde09a" />

Usuarios
<img width="1917" height="1006" alt="image" src="https://github.com/user-attachments/assets/63ab4e74-4cad-47c3-8b97-2c8b17a2bb16" />

Avisos
<img width="1917" height="1006" alt="image" src="https://github.com/user-attachments/assets/3623602e-3e8a-48d0-868e-4411fb71ff0c" />

perfil
<img width="1917" height="646" alt="image" src="https://github.com/user-attachments/assets/44712144-c60f-47f2-aa3e-ced70aca308f" />

Opcion Medico:
Inicio:
<img width="1917" height="923" alt="image" src="https://github.com/user-attachments/assets/4a92be50-7ead-4a12-b746-1c5b9418e5fc" />

Pacientes:
<img width="1917" height="555" alt="image" src="https://github.com/user-attachments/assets/39844b67-d918-401a-bc1d-cf5c5aff1f60" />

Citas:
<img width="1917" height="515" alt="image" src="https://github.com/user-attachments/assets/34c42016-f487-4380-abe6-17c4d705d472" />

Expedientes:
<img width="1917" height="513" alt="image" src="https://github.com/user-attachments/assets/879441c7-5c8c-460a-a9e7-401862958ca4" />

Avisos:
<img width="1917" height="600" alt="image" src="https://github.com/user-attachments/assets/9de79852-9ab6-44cc-b763-67b642705999" />

Perfil:
<img width="1917" height="777" alt="image" src="https://github.com/user-attachments/assets/1c6c26fc-b245-4412-ac2a-27e71b0f8847" />

Opcion Recepcion:
Inicio:
<img width="1917" height="850" alt="image" src="https://github.com/user-attachments/assets/e8a2869e-c141-4203-be63-a5714bfd08c8" />

pacientes:
<img width="1917" height="457" alt="image" src="https://github.com/user-attachments/assets/0bee5e5f-2f8c-42f8-a849-4c7b386eb267" />

citas:
<img width="1917" height="482" alt="image" src="https://github.com/user-attachments/assets/d3e46b17-2cfc-42b2-8e56-24c0d7c412c1" />

Avisos:
<img width="1917" height="482" alt="image" src="https://github.com/user-attachments/assets/85e27bcd-d77c-408b-a0bf-8401a8fb3748" />

Perfil:
<img width="1917" height="657" alt="image" src="https://github.com/user-attachments/assets/8b82b2bf-d7c7-42eb-b682-c56ade74d4ff" />

### 3. Infraestructura, Monitoreo y Pruebas de Resiliencia

Pods Activos en Minikube (`kubectl get pods`)

Dashboards en Grafana 
<img width="1917" height="881" alt="image" src="https://github.com/user-attachments/assets/30ebffee-3b66-490e-9a2c-9f717abcaafa" />
<img width="1917" height="981" alt="image" src="https://github.com/user-attachments/assets/4593032e-fe1d-4a3e-a041-6bb7991f3a02" />

RabbitMQ
<img width="1917" height="325" alt="image" src="https://github.com/user-attachments/assets/539830be-a9e8-4a29-a28d-f7afe000c56e" />
<img width="1917" height="937" alt="image" src="https://github.com/user-attachments/assets/ea1e8a3a-60b7-4429-b908-82e4b23a9af6" />
<img width="1917" height="513" alt="image" src="https://github.com/user-attachments/assets/8c8e82f6-5814-4b57-b800-960714b1289b" />
<img width="1917" height="512" alt="image" src="https://github.com/user-attachments/assets/5662787b-216d-48d1-aacb-d9d98b797b5c" />
<img width="1917" height="712" alt="image" src="https://github.com/user-attachments/assets/db50d80e-c8eb-434e-9351-5b732de1ffd7" />
<img width="1917" height="645" alt="image" src="https://github.com/user-attachments/assets/21429fab-edf2-4bdb-a3f2-27f9d2b44358" />

postgresSQL
<img width="1917" height="502" alt="image" src="https://github.com/user-attachments/assets/f93c0e3f-ef26-409d-af57-bfa8727a9b5e" />
Autenticador:
<img width="1917" height="701" alt="image" src="https://github.com/user-attachments/assets/2d6555e5-7294-47b5-a1ea-84e3dbda6144" />
pacientes:
<img width="1917" height="1011" alt="image" src="https://github.com/user-attachments/assets/f4870b97-c959-4a45-ba0e-cfe7b51f6bd0" />
citas:
<img width="1917" height="1005" alt="image" src="https://github.com/user-attachments/assets/9a9fdb6d-f908-4e86-9649-f4867eab6c54" />
expedientes:
<img width="1917" height="990" alt="image" src="https://github.com/user-attachments/assets/482a5109-8c89-4318-889c-4d582c6cacbf" />
notificaciones:
<img width="1917" height="558" alt="image" src="https://github.com/user-attachments/assets/09f265b6-1d5e-4ba1-a6af-f9ef9b5afb7f" />

Trazas Distribuidas en Jaeger
<img width="1917" height="927" alt="image" src="https://github.com/user-attachments/assets/48845d82-82ac-4fe8-bdd9-28110fde4853" />
<img width="1917" height="650" alt="image" src="https://github.com/user-attachments/assets/aaa90701-7655-4671-a56c-760e1e9f1381" />

prometheus
<img width="1917" height="1015" alt="image" src="https://github.com/user-attachments/assets/3ea8cc4e-b231-4fbf-96dc-cdd1c8837526" />

Prueba de Resiliencia / Chaos Engineering

## Solución de Problemas Comunes

* **Un Pod permanece en estado `PodInitializing` o `CrashLoopBackOff` al iniciar:**
  Espera entre 60 y 90 segundos mientras PostgreSQL y RabbitMQ completan sus *health checks* iniciales y los microservicios aplican sus migraciones con Alembic. Verifica nuevamente con `kubectl get pods -n medicore`.
<img width="487" height="241" alt="image" src="https://github.com/user-attachments/assets/8398e11d-bc90-4e9c-aa18-532dc6b42300" />

* **El navegador no carga `http://localhost:8080/`:**
  Comprueba que las ventanas minimizadas de `kubectl port-forward` sigan abiertas en segundo plano. Si se cerraron, vuelve a ejecutar el script de exposición de servicios.

* **No se puede acceder desde otro dispositivo en la red local:**
  Verifica que el Firewall de Windows permita conexiones entrantes en los puertos `8080`, `3000`, `16686` y `9090`, y confirma la IPv4 actual del equipo anfitrión.

## ⚠️Aviso Legal y Académico⚠️

* **Datos Ficticios:** Todos los pacientes, médicos, diagnósticos y credenciales incluidos en este repositorio son 100% ficticios y fueron generados exclusivamente con fines educativos y de demostración técnica.

* **Uso Académico:** MediCore es un proyecto universitario desarrollado para la asignatura de Computación Tolerante a Fallas. No constituye un sistema hospitalario certificado ni sustituye el criterio de profesionales de la salud.
