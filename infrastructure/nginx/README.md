# API Gateway

Reservado para las fases 6 y 7.

Nginx será el único punto de entrada del navegador: TLS, CORS, límites y reparto hacia los cinco servicios. No validará el JWT y no contendrá reglas de negocio. La configuración se escribe cuando las rutas de negocio existan.

El `frontend/nginx.conf` actual es otro archivo: solo sirve el build estático dentro del contenedor del frontend.
