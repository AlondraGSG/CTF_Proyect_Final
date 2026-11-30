# MediCore

Sistema web de gestión de una clínica de demostración, organizado en microservicios. Usa datos ficticios. No es un sistema hospitalario certificado y no sustituye el criterio de un profesional de la salud.

## Estado

Fase 12 terminada en el Minikube local: Chaos Mesh 2.8.8 instalado y cinco experimentos medidos y retirados. La publicación en GHCR y el despliegue remoto siguen sin ejecutarse.

| Fase | Estado |
|---|---|
| 1. Arquitectura | Aprobada. El diseño queda en `docs/architecture.md`. |
| 2. Esqueleto | Hecha. Carpetas, dependencias fijadas, salud de los servicios y pantalla inicial. |
| 3. Backend | Hecha. Login, pacientes, citas, expedientes y avisos, con validación y permisos. |
| 4. Datos y mensajería | Hecha. PostgreSQL 18.7, una base por servicio, Alembic y RabbitMQ 4.4.1. |
| 5. Frontend y marca completa | Hecha. Pantallas, gráficas con datos de API y logotipo recortado. |
| 6. Integración | Hecha. Nginx, flujos por el gateway y persistencia comprobada. |
| 7. Docker Compose | Hecha. Imágenes construidas y la plataforma arranca con un comando. |
| 8. Seguridad | Hecha. Rol vigente, Argon2, auditoría y logs sin texto clínico. |
| 9. Minikube | Hecha. Manifiestos aplicados, pods listos, escala y volumen comprobados. |
| 10. Observabilidad | Hecha. Collector, Jaeger, Prometheus y Grafana en el clúster, con trazas, métricas y logs comprobados. |
| 11. CI/CD | Hecha en el repositorio. Lint, pruebas unitarias, integración, imágenes y Trivy están en `.github/workflows/ci.yml`. GHCR y el despliegue no se han ejecutado. |
| 12. Chaos Engineering | Hecha en el Minikube local. Chaos Mesh 2.8.8 instalado, cinco experimentos medidos y borrados. El detalle está en `docs/chaos-engineering.md`. |
| 13 | Pendiente. |

Lo que responde hoy:

- `GET /health/live` de cada servicio devuelve 200.
- `GET /health/ready` devuelve 503 con `database=not_configured` si la URL de ese servicio está vacía. Con la URL y Postgres accesible responde 200 y `storage=postgresql`.
- Auth inicia sesión con los tres usuarios de demostración, emite JWT RS256 y rota el refresh.
- Patients, Appointments, Medical Records y Notifications exponen las rutas de `docs/api-documentation.md`.
- El navegador entra por Nginx en http://127.0.0.1:8080/ y, desde otro dispositivo de la red local, por el puerto 8080 de esta PC. HTTPS local sigue en el puerto 8443, solo en esta máquina, con un certificado no confiable. Con el clúster en marcha, Grafana, Jaeger, Prometheus, Adminer, RabbitMQ y PostgreSQL también se abren en la IPv4 de esta PC para la subred local. Los puertos están en `docs/arranque.md`.

`docker compose up --build -d` es el arranque de la plataforma sin observabilidad. Con Minikube encendido el camino es `docs/arranque.md`. El collector, Jaeger, Prometheus y Grafana corren solo en el clúster.

## Ajuste respecto del diseño

La propuesta fijaba Python 3.13. Esta laptop tiene CPython 3.14.4 y FastAPI 0.165 admite Python 3.11 o superior. El proyecto adopta **Python 3.14** para que el intérprete local y los Dockerfiles coincidan. El resto de versiones de la fase 1 se mantiene. TypeScript queda en 6.0.3: la 7.0.2 ya está publicada, pero typescript-eslint 8.74 solo admite versiones anteriores a la 6.1.

## Estructura

```text
medicore/
├── frontend/                  Interfaz React
├── backend/
│   ├── common/                JWT, errores, log JSON y arranque de trazas
│   ├── auth-service/
│   ├── patients-service/
│   ├── appointments-service/
│   ├── medical-records-service/
│   └── notifications-service/
├── infrastructure/            Reservado para Nginx, Compose y Kubernetes
├── monitoring/                Collector, Prometheus, Grafana y nota de Jaeger
├── tests/                     Reservado para integración y E2E
├── docs/                      Diseño aprobado e estado real
└── presentation/              La PPTX se genera en la fase 13 con evidencias reales
```

`docker-compose.yml` levanta la plataforma de la fase 7. La observabilidad está en los manifiestos de Kubernetes.

## Requisitos de la fase 2

- Windows con PowerShell.
- Python 3.14.
- Node.js 26 LTS.
- Git. En esta máquina el ejecutable está en `C:\Program Files\Git\cmd\git.exe` y no forma parte del PATH de PowerShell.

Docker, Minikube y Helm hacen falta a partir de las fases 7, 9 y 12.

La carpeta del proyecto está dentro de OneDrive. Conviene pausar la sincronización de `medicore` antes de instalar dependencias grandes: OneDrive puede bloquear `node_modules` y los entornos virtuales.

## Comprobaciones

Backend, desde la raíz del repositorio:

```powershell
python -m venv backend\.venv
backend\.venv\Scripts\python -m pip install -r backend\requirements-dev.txt
$services = @(
  "auth-service",
  "patients-service",
  "appointments-service",
  "medical-records-service",
  "notifications-service",
  "common"
)
foreach ($service in $services) {
  Push-Location "backend\$service"
  ..\.venv\Scripts\python -m pytest
  Pop-Location
}
backend\.venv\Scripts\ruff check backend
```

Para abrir la clínica, seguir `docs/arranque.md`. Ese archivo se actualiza al cerrar cada fase.

## Documentación

| Documento | Contenido en esta fase |
|---|---|
| `docs/arranque.md` | Pasos para levantar el sistema. Se actualiza al cerrar cada fase. |
| `docs/api-documentation.md` | Rutas. Memoria si la URL está vacía; PostgreSQL si está definida. |
| `docs/deployment.md` | Compose y Minikube en marcha, no a la vez. |
| `docs/security.md` | Controles revisados en la fase 8. TLS interno y Secrets de Kubernetes siguen pendientes. |
| `docs/monitoring.md` | Collector, Jaeger, Prometheus y Grafana en Minikube. |
| `docs/chaos-engineering.md` | Cinco experimentos medidos en el Minikube local y ya retirados. |
| `docs/branding.md` | Logotipo original, recorte y decisión sobre el fondo. |

## Identidad visual

El archivo recibido se copió sin edición a `frontend/public/assets/brand/medicore-logo-original.jpg`. El recorte para la interfaz está en `medicore-logo.png` y el favicon en `medicore-favicon.png`. No hay variante oscura: el halo está horneado en el fondo claro.
