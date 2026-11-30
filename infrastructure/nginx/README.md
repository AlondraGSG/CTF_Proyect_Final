# API Gateway

Nginx 1.30 Alpine es la entrada del navegador. No valida el JWT y no contiene reglas de negocio.

`nginx.conf` reparte `/api/auth` y `/api/users` hacia Auth, y el resto hacia su servicio, quitando el prefijo `/api`. `/internal` responde 404. El login admite 10 solicitudes por segundo, con una ráfaga de 5. El resto de `/api` admite 30 por segundo, con una ráfaga de 20. El plazo de proxy es de 10 segundos y el cuerpo máximo es 1 MB.

La interfaz y las API salen del mismo origen, así que el navegador no hace una llamada entre orígenes. El puerto 8080 es HTTP y, en Compose y en el reenvío de Minikube, escucha en las interfaces de la PC para la red local. El puerto 8443 es TLS solo en `127.0.0.1`, con un certificado local de 30 días que no se versiona.

En el Compose, `nginx.compose.conf` habla con los nombres `auth`, `patients`, `appointments`, `records`, `notifications` y `frontend`. El atajo del host sigue siendo `powershell -ExecutionPolicy Bypass -File .\scripts\dev-gateway.ps1`, que monta `nginx.conf` y usa `host.docker.internal`. El detalle está en `docs/arranque.md`.

`frontend/nginx.conf` solo entrega el build estático dentro de la imagen del frontend.
