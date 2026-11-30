# Manifiestos de Kubernetes

El directorio se aplica con `kubectl apply -k infrastructure/kubernetes/base`.

Incluye el namespace `medicore`, un Deployment y un Service por pieza, el Secret `medicore-app` con los valores ilustrativos, ConfigMaps del gateway y del SQL inicial, tres PVC, Ingress hacia el gateway, probes, requests y limits. Patients y Appointments tienen un HPA de 1 a 3 réplicas al 70 % de CPU. La demostración queda en una réplica.

`files/` repite `nginx.compose.conf`, `proxy_params.conf` e `init-databases.sql`. Kustomize no lee carpetas padre. Si cambia el gateway o el SQL, hay que copiar aquí el archivo nuevo.

Postgres y AMQP no tienen Service de tipo NodePort. La entrada del navegador es el gateway, por Ingress `medicore.local` o por `kubectl port-forward`. Adminer es el visor de tablas y también queda solo dentro del clúster.

`observability.yaml` añade el collector, Jaeger, Prometheus y Grafana. `files/` también guarda `collector.yaml`, `prometheus.yml` y el tablero. Si cambia `monitoring/`, hay que copiar esos archivos aquí antes de aplicar. En este nodo de 2 CPU el HPA de Patients y Appointments conviene quitarlo después del apply: el detalle está en `docs/arranque.md`.
