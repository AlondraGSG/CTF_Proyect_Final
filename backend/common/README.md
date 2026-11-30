# medicore-common

Biblioteca interna de los cinco servicios. Versión `0.3.0`.

## Qué hace

- Firma y verificación local de JWT RS256.
- Errores `application/problem+json`.
- Redacción de contraseñas, tokens y texto clínico antes de un log.
- Arranque de OpenTelemetry. Exporta solo cuando `OTEL_EXPORTER_OTLP_ENDPOINT` tiene valor.
- Conexión PostgreSQL, Alembic, outbox y consumidores de RabbitMQ.

Los servicios la cargan por `PYTHONPATH`. No es un proceso independiente. El collector y los tableros llegan en la fase 10.
