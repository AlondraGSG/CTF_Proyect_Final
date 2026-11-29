# MediCore

Sistema web de gestión de una clínica de demostración, organizado en microservicios. Usa datos ficticios. No es un sistema hospitalario certificado y no sustituye el criterio de un profesional de la salud.

## Estado

Fase 2 terminada en el repositorio: estructura, configuración, documentación de diseño y comprobaciones del esqueleto.

| Fase | Estado |
|---|---|
| 1. Arquitectura | Aprobada. El diseño queda en `docs/architecture.md`. |
| 2. Esqueleto | Hecha. Carpetas, dependencias fijadas, salud de los servicios y pantalla inicial. |
| 3. Backend | Pendiente. |
| 4. Datos y mensajería | Pendiente. |
| 5. Frontend y marca completa | Pendiente. El logotipo original ya está copiado, sin rediseño. |
| 6 a 13 | Pendientes. |

Lo que responde hoy:

- `GET /health/live` de cada servicio devuelve 200.
- `GET /health/ready` devuelve 503 porque PostgreSQL todavía no está conectado.
- El frontend compila y muestra el logotipo oficial sobre la paleta medida.

Lo que todavía no existe: login, pacientes, citas, expedientes, notificaciones, Docker Compose en marcha, Kubernetes, observabilidad y la presentación.

## Ajuste respecto del diseño

La propuesta fijaba Python 3.13. Esta laptop tiene CPython 3.14.4 y FastAPI 0.165 admite Python 3.11 o superior. El proyecto adopta **Python 3.14** para que el intérprete local y los Dockerfiles coincidan. El resto de versiones de la fase 1 se mantiene. TypeScript queda en 6.0.3: la 7.0.2 ya está publicada, pero typescript-eslint 8.74 solo admite versiones anteriores a la 6.1.

## Estructura

```text
medicore/
├── frontend/                  Interfaz React
├── backend/
│   ├── common/                Biblioteca interna, todavía sin JWT
│   ├── auth-service/
│   ├── patients-service/
│   ├── appointments-service/
│   ├── medical-records-service/
│   └── notifications-service/
├── infrastructure/            Reservado para Nginx, Compose y Kubernetes
├── monitoring/                Reservado para Prometheus, Grafana, Jaeger y OpenTelemetry
├── tests/                     Reservado para integración y E2E
├── docs/                      Diseño aprobado e estado real
└── presentation/              La PPTX se genera en la fase 13 con evidencias reales
```

`docker-compose.yml` no está en esta fase. Un compose a medias parecería un sistema desplegable. Se añade en la fase 7, cuando los servicios tengan persistencia y gateway.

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

Frontend:

```powershell
cd frontend
npm install
npm test
npm run lint
npm run build
npm run dev
```

## Documentación

| Documento | Contenido en esta fase |
|---|---|
| `docs/architecture.md` | Diseño aprobado. |
| `docs/api-documentation.md` | Contratos previstos, marcados como no implementados. |
| `docs/deployment.md` | Procedimiento futuro. Nada se ha desplegado. |
| `docs/security.md` | Controles decididos. Todavía no activos. |
| `docs/monitoring.md` | Stack decidido. Todavía no instalado. |
| `docs/chaos-engineering.md` | Escenarios. Ninguno ejecutado. |
| `docs/branding.md` | Análisis del logotipo y lo que falta por derivar. |

## Identidad visual

El archivo recibido se copió sin edición a `frontend/public/assets/brand/medicore-logo-original.jpg`. Las variantes PNG, el recorte y el favicon dedicado esperan a la fase 5.
