# Arranque

Vigente al cerrar la fase 12. Este archivo se actualiza al cerrar cada fase.

Los comandos se ejecutan en PowerShell, desde la raíz del repositorio. Docker Desktop tiene que estar abierto. No enciendas Compose y Minikube a la vez. La integración continua no cambia este arranque. Chaos Mesh tampoco: el controlador vive en el namespace `chaos-mesh` y los experimentos de `infrastructure/kubernetes/chaos` no entran en `kubectl apply -k`.

## 1. Minikube

1. Si el Compose está encendido:

```powershell
docker compose --profile tools down
```

2. Levantar el clúster. En esta máquina el perfil ya existe con Kubernetes 1.37.0, 4000 MiB y 2 CPU. Minikube 1.39 no cambia esos dos valores sin borrar el clúster, y 8192 MiB no caben en el motor de Docker.

```powershell
minikube start --driver=docker --kubernetes-version=v1.37.0
minikube addons enable ingress
minikube addons enable metrics-server
```

3. Cargar las imágenes ya construidas por Compose:

```powershell
minikube image load medicore-auth:latest
minikube image load medicore-patients:latest
minikube image load medicore-appointments:latest
minikube image load medicore-records:latest
minikube image load medicore-notifications:latest
minikube image load medicore-frontend:latest
```

4. Aplicar los manifiestos y esperar:

```powershell
kubectl apply -k infrastructure/kubernetes/base
kubectl get pods -n medicore
kubectl get svc -n medicore
```

5. Abrir la clínica en esta PC y en la red local:

```powershell
kubectl port-forward --address 0.0.0.0 -n medicore svc/gateway 8080:8080
```

En esta máquina: http://127.0.0.1:8080/. En otro dispositivo de la misma red: http://192.168.1.8:8080/ mientras esa sea la IPv4 de Ethernet. La regla «MediCore gateway LAN» admite TCP 8080 desde la subred local.

HTTPS del gateway queda en el clúster. El certificado solo vale para localhost, así que la demostración en la LAN usa el puerto 8080.

6. Escalar a mano, si hace falta:

```powershell
kubectl scale deployment/patients -n medicore --replicas=2
kubectl scale deployment/patients -n medicore --replicas=1
```

El HPA de Patients y Appointments admite de 1 a 3 réplicas. En este nodo de 2 CPU el proceso en reposo supera el 70 % de los 250m pedidos y el HPA sube a 3. Eso deja a RabbitMQ sin tiempo de CPU. Después de aplicar, en esta máquina:

```powershell
kubectl delete hpa -n medicore patients appointments
kubectl scale deployment/patients deployment/appointments -n medicore --replicas=1
```

7. Observabilidad, base y mensajería, visibles en esta PC y en la LAN:

```powershell
kubectl port-forward --address 0.0.0.0 -n medicore svc/grafana 3000:3000
kubectl port-forward --address 0.0.0.0 -n medicore svc/jaeger 16686:16686
kubectl port-forward --address 0.0.0.0 -n medicore svc/prometheus 9090:9090
kubectl port-forward --address 0.0.0.0 -n medicore svc/adminer 8081:8080
kubectl port-forward --address 0.0.0.0 -n medicore svc/rabbitmq 15672:15672
kubectl port-forward --address 0.0.0.0 -n medicore svc/postgres 5432:5432
```

La regla «MediCore plataformas LAN» admite esos puertos solo desde la subred local. Sustituye `192.168.1.8` si Ethernet tiene otra IPv4.

| Servicio | En la LAN | Acceso |
|---|---|---|
| Grafana | http://192.168.1.8:3000/ | `admin` / `Medicore-Grafana-Demo-2026`. El tablero es MediCore. |
| Jaeger | http://192.168.1.8:16686/ | La lista de servicios es `/api/v3/services`. |
| Prometheus | http://192.168.1.8:9090/ | |
| Adminer | http://192.168.1.8:8081/ | Motor PostgreSQL, servidor `postgres`, usuario `postgres`, contraseña `local-demo-password`. |
| RabbitMQ | http://192.168.1.8:15672/ | `medicore` / `local-rabbit-password`. |
| PostgreSQL | `192.168.1.8:5432` | Usuario `postgres`, contraseña `local-demo-password`. Cada servicio tiene su propio usuario en `.env.example`. |

Los logs de una API:

```powershell
kubectl logs -n medicore deploy/auth
```

Para apagar el clúster: `minikube stop`. No enciendas Compose hasta que Minikube esté parado.

Chaos Mesh no forma parte de este arranque. Si el namespace `chaos-mesh` ya existe, el controlador puede seguir en reposo. Un experimento solo se aplica con `kubectl apply -f` sobre un archivo de `infrastructure/kubernetes/chaos` y se borra al terminar. El resultado de la fase 12 está en `docs/chaos-engineering.md`.

Adminer también abre http://192.168.1.8:8081/?pgsql=postgres&username=postgres&db=medicore_patients. El motor tiene que decir PostgreSQL.

## 2. Entrar

1. Administración: `admin@medicore.example` / `Medicore-Admin-Demo-2026`
2. Médico: `elena.rios@medicore.example` / `Medicore-Doctor-Demo-2026`
3. Recepción: `recepcion@medicore.example` / `Medicore-Reception-Demo-2026`

## 3. Compose, con Minikube apagado

```powershell
minikube stop
docker compose up --build -d
```

http://127.0.0.1:8080/ y, desde la LAN, el puerto 8080 de esta PC. En Compose, Adminer, RabbitMQ y el HTTPS 8443 siguen en `127.0.0.1`. La vista de Grafana, Jaeger, Prometheus, Adminer, RabbitMQ y PostgreSQL para la clase es la del paso 7, con Minikube encendido.

Adminer, solo con Compose:

```powershell
docker compose --profile tools up -d adminer
```

http://127.0.0.1:8081/?pgsql=postgres&username=postgres&db=medicore_patients y la contraseña `local-demo-password`.

## 4. Pruebas

1. Seguridad por el gateway, con el puerto 8080 publicado o reenviado:

```powershell
$env:MEDICORE_E2E = "1"
backend\.venv\Scripts\python -m pytest -q tests\e2e\test_security.py
```

2. Backend, desde cada servicio, con `backend\.venv\Scripts\python -m pytest`.
3. Frontend, dentro de `frontend`: `npm test`, `npm run lint` y `npm run build`.
