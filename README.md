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

```
# 1. Ir al directorio del proyecto
cd C:\Users\CTF\OneDrive\Escritorio\medicore

# 2. Iniciar el clúster de Minikube con driver Docker
minikube start --driver=docker --kubernetes-version=v1.37.0

# 3. Verificar que todos los pods estén listos (1/1 Running)
kubectl get pods -n medicore

# O esperar automáticamente hasta que todos estén listos:
kubectl wait --for=condition=ready pod --all -n medicore --timeout=180s

```

### 2. Exponer los Servicios (Port-Forward)

Una vez que todos los pods aparezcan en estado `Running`, ejecuta el siguiente bloque en PowerShell para habilitar el acceso local y en red (`0.0.0.0`) mediante ventanas minimizadas:

```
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

> **Nota:** Si necesitas acceder desde otro dispositivo conectado a la misma red local, consulta tu dirección IPv4 ejecutando `Get-NetIPAddress -AddressFamily IPv4 -InterfaceAlias ETH` (ejemplo en laboratorio: `192.168.1.8`) o utiliza `localhost` en tu misma máquina.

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

### 1. Interfaz Clínica (Login y Dashboard Principal)

Pantalla de Inicio de Sesión 

Dashboard General y Métricas 

### 2. Gestión de Pacientes, Citas y Expedientes

Agenda de Citas Médicas

Expediente Clínico (Vista Médico)

### 3. Infraestructura, Monitoreo y Pruebas de Resiliencia

Pods Activos en Minikube (`kubectl get pods`)

Dashboards en Grafana 

Trazas Distribuidas en Jaeger

Prueba de Resiliencia / Chaos Engineering

## Solución de Problemas Comunes

* **Un Pod permanece en estado `PodInitializing` o `CrashLoopBackOff` al iniciar:**
  Espera entre 60 y 90 segundos mientras PostgreSQL y RabbitMQ completan sus *health checks* iniciales y los microservicios aplican sus migraciones con Alembic. Verifica nuevamente con `kubectl get pods -n medicore`.

* **El navegador no carga `http://localhost:8080/`:**
  Comprueba que las ventanas minimizadas de `kubectl port-forward` sigan abiertas en segundo plano. Si se cerraron, vuelve a ejecutar el script de exposición de servicios.

* **No se puede acceder desde otro dispositivo en la red local:**
  Verifica que el Firewall de Windows permita conexiones entrantes en los puertos `8080`, `3000`, `16686` y `9090`, y confirma la IPv4 actual del equipo anfitrión.

## ⚠️Aviso Legal y Académico⚠️

* **Datos Ficticios:** Todos los pacientes, médicos, diagnósticos y credenciales incluidos en este repositorio son 100% ficticios y fueron generados exclusivamente con fines educativos y de demostración técnica.

* **Uso Académico:** MediCore es un proyecto universitario desarrollado para la asignatura de Computación Tolerante a Fallas. No constituye un sistema hospitalario certificado ni sustituye el criterio de profesionales de la salud.
