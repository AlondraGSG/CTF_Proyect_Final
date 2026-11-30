# Observabilidad

Estado: el stack corre en el clúster Minikube, namespace `medicore`. Compose no lo incluye. No se encendió Compose mientras Minikube estaba arriba.

| Pieza | Versión | Uso |
|---|---|---|
| OpenTelemetry Collector contrib | 0.166.0 | Recibe OTLP HTTP en `otel-collector:4318` y entrega trazas a Jaeger. El conector `span_metrics` publica llamadas y latencia en el puerto 8889. Las métricas propias del proceso salen por el puerto 8888. |
| Jaeger | 2.23.0 | All-in-one con memoria. La interfaz está en el puerto 16686. La búsqueda HTTP es `/api/v3/services` y `/api/v3/traces`. |
| Prometheus | 3.16.0 | Raspa 8889, 8888 y cAdvisor a través del API server. Retención de 6 horas. |
| Grafana OSS | 13.3.2 | Tablero `MediCore`. Usuario `admin`, contraseña `Medicore-Grafana-Demo-2026`. El alta de cuentas está cerrada. |

Las cinco API exportan trazas solo si existe `OTEL_EXPORTER_OTLP_ENDPOINT`. En el clúster vale `http://otel-collector:4318/v1/traces`. Los logs siguen en la salida estándar, en JSON, y se leen con `kubectl logs`. No hay Loki.

El tablero consulta `traces_span_metrics_calls_total` y `traces_span_metrics_duration_milliseconds_bucket` con `span_kind="SPAN_KIND_SERVER"`, más CPU y memoria de cAdvisor en el namespace `medicore`.

Comprobado en este clúster: Jaeger devolvió el span `POST /auth/login` de `auth-service` con estado 200; Prometheus tenía los tres targets en `up` y tasa de los cinco servicios; Grafana 13.3.2 abrió el tablero y las cinco series de tráfico. Los paneles de CPU y memoria devolvieron series de cAdvisor.

Grafana no descarga plugins al arrancar (`GF_PLUGINS_PREINSTALL_DISABLED=true`). La primera imagen tarda en bajar: el collector pesa unos 116 MB y Grafana unos 508 MB.
