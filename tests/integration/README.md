# Pruebas de integración

La prueba de Postgres y RabbitMQ está en `backend/appointments-service/tests/test_persistence.py`. Se omite salvo que `MEDICORE_INTEGRATION` valga `1`.

El recorrido por Nginx está en `tests/e2e/test_gateway.py`. Se omite salvo que `MEDICORE_E2E` valga `1` y el gateway del paso de arranque esté en marcha.
