# Despliegue

Estado: Docker Compose y Minikube ejecutados. Prometheus 3.16.0, Grafana 13.3.2, Jaeger 2.23.0 y el collector 0.166.0 corren en el clúster. Compose no los levanta. Chaos Mesh 2.8.8 está en el namespace `chaos-mesh` y sus experimentos no se aplican con la clínica. El workflow de GitHub Actions construye las imágenes y solo publica en GHCR desde `main`; el despliegue remoto está apagado.

## Docker Compose

El comando es `docker compose up --build -d`, desde la raíz. Incluye el frontend, Nginx, los cinco servicios, PostgreSQL 18.7 y RabbitMQ 4.4.1.

No lo enciendas a la vez que Minikube. Esta laptop asigna unos 7,6 GiB a Docker.

## Minikube

El clúster ya existía y quedó en marcha: Minikube 1.39.0, Kubernetes 1.37.0, driver docker, 4000 MiB y 2 CPU. `minikube start` avisó que no puede cambiar memoria ni CPU sin borrar el clúster. 8192 MiB no caben en el motor de Docker de esta máquina.

```powershell
minikube start --driver=docker --cpus=4 --memory=5120 --kubernetes-version=v1.37.0
minikube addons enable ingress
minikube addons enable metrics-server
```

Esas dos últimas líneas sí se ejecutaron. Las imágenes de la aplicación se cargaron con `minikube image load`. Postgres, RabbitMQ, Nginx, Alpine y BusyBox los baja el clúster.

```powershell
kubectl apply -k infrastructure/kubernetes/base
kubectl get pods -n medicore
kubectl get svc -n medicore
kubectl port-forward --address 0.0.0.0 -n medicore svc/gateway 8080:8080
```

Abre http://127.0.0.1:8080/ en esta PC y `http://<IPv4 de Ethernet>:8080/` en la LAN. Grafana, Jaeger, Prometheus, Adminer, la consola de RabbitMQ y PostgreSQL se reenvían con `--address 0.0.0.0`, como indica `docs/arranque.md`. El firewall solo admite esos puertos desde la subred local. El Ingress publica `medicore.local` en la IP del nodo de Minikube, que no es la LAN de la casa.

Escalar, por ejemplo, Patients:

```powershell
kubectl scale deployment/patients -n medicore --replicas=2
kubectl logs -n medicore deploy/auth
```

El request de CPU de las API es 250m. En este nodo el reposo igual supera el 70 % y el HPA pasa Patients y Appointments a 3 réplicas. Durante la fase 10 esos HPA se quitaron del clúster en marcha y las dos API quedaron en una réplica, para que RabbitMQ siguiera respondiendo. Los manifiestos conservan el HPA de 1 a 3. `docs/arranque.md` dice cómo quitarlo en esta máquina.

## Observabilidad

Los cuatro procesos están en `infrastructure/kubernetes/base/observability.yaml`. Las API apuntan a `http://otel-collector:4318/v1/traces`. Grafana, Jaeger y Prometheus se abren con `kubectl port-forward --address 0.0.0.0`, como indica `docs/arranque.md`.

## Diferencias

Compose publica el gateway en el localhost del escritorio y guarda los datos en volúmenes Docker con nombre. Kubernetes usa su propio containerd: hay que cargar las imágenes. Los secretos van en el Secret `medicore-app`. El almacenamiento es un PVC de la clase `standard`. El HPA solo existe en el clúster. La función de las cinco API, el gateway y las bases es la misma.

## Recursos

Para el Compose completo conviene una laptop con 16 GiB de RAM. No conviene tener el Compose completo y Minikube encendidos a la vez.

La carpeta está en OneDrive. Los volúmenes de bases de datos son volúmenes del clúster, no carpetas sincronizadas.
