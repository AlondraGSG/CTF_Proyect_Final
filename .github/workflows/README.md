# GitHub Actions

Dos workflows, sin secretos escritos en el YAML. `GITHUB_TOKEN` lo inyecta Actions y solo se usa para entrar a GHCR.

## `ci.yml`

Se dispara en cada `push` y en cada pull request.

1. Ruff y Pytest de Auth, Patients, Appointments, Medical Records, Notifications y `common`. No define `AUTH_BASE_URL` ni `MEDICORE_INTEGRATION`, así que las pruebas unitarias no llaman a Auth ni a Postgres.
2. ESLint, `tsc -b` y Vitest del frontend.
3. PostgreSQL 18.7 y RabbitMQ 4.4.1 como servicios del job. Carga `infrastructure/docker/init-databases.sql` y ejecuta `backend/appointments-service/tests/test_persistence.py` con `MEDICORE_INTEGRATION=1`.
4. Construye las seis imágenes con los mismos Dockerfile del repositorio.
5. Trivy 0.76.2 lista HIGH y CRITICAL sin parches. El informe no corta el workflow: todavía no hay un escaneo ejecutado en GitHub que justifique un umbral.
6. Publica en `ghcr.io/<owner>/medicore-<nombre>` solo si el evento es `push` a `main`. En el resto de ramas y en los pull requests la imagen se queda en el runner.

Las pruebas del gateway (`tests/e2e`) siguen fuera: piden el Nginx ya levantado.

## `deploy.yml`

Solo `workflow_dispatch`. El job está condicionado a la variable `MEDICORE_DEPLOY_ENABLED=true`. Sin ella no corre. Con ella falla y dice que no hay clúster. No se ha ejecutado.
