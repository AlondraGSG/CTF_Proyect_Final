# Observabilidad

La configuración que usa el clúster está aquí y se copia a `infrastructure/kubernetes/base/files/` porque Kustomize no lee carpetas padre.

- `otel/collector.yaml` — collector 0.166.0.
- `prometheus/prometheus.yml` — Prometheus 3.16.0.
- `grafana/` — datasource, proveedor y tablero MediCore.
- `jaeger/` — Jaeger 2.23.0 arranca con la configuración all-in-one de la imagen. No hace falta un archivo propio.

El despliegue vive en `infrastructure/kubernetes/base/observability.yaml`. Compose no levanta este stack. El detalle y la comprobación están en `docs/monitoring.md`.
