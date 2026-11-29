# Despliegue

Estado: no hay despliegue. Docker Compose, Minikube y el gateway todavía no se han construido ni ejecutado.

## Docker Compose

Llegará en la fase 7. El comando previsto es `docker compose up --build`. Incluirá frontend, Nginx, los cinco servicios, PostgreSQL 18.7, RabbitMQ 4.4.1, Prometheus, Grafana, Jaeger y el OpenTelemetry Collector.

PostgreSQL y el puerto AMQP no se publicarán en interfaces abiertas. Un perfil `core` permitirá trabajar sin la pila de observabilidad cuando la memoria de la laptop no alcance.

Los Dockerfiles del esqueleto ya existen. No se han construido en esta fase, así que no se afirma que las imágenes arranquen.

## Minikube

Previsto para la fase 9:

```text
minikube start --cpus=4 --memory=8192 --kubernetes-version=v1.37.0
minikube addons enable ingress
minikube addons enable metrics-server
```

Esos comandos no se han ejecutado. Hace falta Minikube 1.39. Los manifiestos vivirán en `infrastructure/kubernetes/base`. La demostración normal usará una réplica por servicio. El HPA de Patients y Appointments quedará definido entre 1 y 3 réplicas.

Compose y Kubernetes deberán ejecutar la misma versión funcional. Hasta la fase 7 no hay una versión funcional que desplegar, solo el esqueleto.

## Recursos

Para el Compose completo conviene una laptop con 16 GiB de RAM y unos 8 GiB asignados a Docker. No conviene tener el Compose completo y Minikube encendidos a la vez.

La carpeta está en OneDrive. Los volúmenes de bases de datos serán volúmenes Docker, no carpetas sincronizadas.
