# Docker

`compose.data.yml` levanta solo PostgreSQL 18.7 y RabbitMQ 4.4.1 para desarrollo local. Publica `127.0.0.1:5432`, `127.0.0.1:5672` y `127.0.0.1:15672`. `init-databases.sql` crea un rol y una base por servicio. El volumen de Postgres es nominado; no se monta el directorio de OneDrive.

```powershell
docker compose -f infrastructure/docker/compose.data.yml up -d
```

El Compose de toda la plataforma está en la raíz: `docker compose up --build -d`. Los Dockerfiles de las API se construyen con contexto `backend/`. No lo levantes a la vez que este archivo: los dos publican la consola de RabbitMQ en `127.0.0.1:15672`.
