# Seguridad

Estado: revisada en la fase 8. Los controles de abajo están en el código y cubiertos por pruebas. TLS entre contenedores no se añadió: en esta laptop no hay una malla. En Kubernetes los valores ilustrativos están en el Secret `medicore-app`.

## Controles

- Las contraseñas se guardan solo como hash Argon2id. El proceso usa los parámetros de la biblioteca. Las pruebas bajan el coste con `MEDICORE_ARGON_TEST=1`.
- El access token RS256 dura 15 minutos y lleva sujeto, rol, emisión, caducidad y `jti`. No lleva datos clínicos.
- El refresh es opaco, dura 7 días, se guarda hasheado y rota en cada uso. Presentar un refresh ya usado revoca la familia. Un cambio de rol revoca los refresh de esa cuenta.
- Auth conserva la clave privada. En Compose está en el volumen `jwt-keys`, legible por el usuario de la API, y no se publica. Los demás servicios solo montan la misma carpeta para leer la clave pública.
- Si `AUTH_BASE_URL` está definida, cada operación autorizada consulta `GET /internal/users/{id}` antes de seguir. Un rol distinto, una cuenta inactiva o Auth caído responden 401. Auth no se llama a sí mismo: lo comprueba en su base, porque una llamada al mismo proceso bloquearía el único worker.
- Un usuario no puede cambiar su propio rol.
- Nginx responde 404 en `/internal` y no valida el JWT. Cada servicio vuelve a autorizar la operación.
- Las rutas `/internal` de los servicios exigen `X-Internal-Token`.
- Los logs JSON llevan método, ruta, estado y duración. No copian el cuerpo. La auditoría guarda actor, acción e identificador, no la nota ni la contraseña.
- El administrador ve metadatos del expediente y recibe 403 al pedir las notas. El recepcionista no entra a expedientes.
- El navegador y las API salen del mismo origen. No hay cabecera de origen cruzado.
- `.env` permanece fuera de Git. `.env.example` y el Compose solo traen valores ilustrativos.

## Pruebas

`backend/common/tests/test_security.py` cubre el corte de rol y la ausencia de la nota en el log. Auth cubre el hash y la auditoría. Expedientes cubren el rol y que la auditoría no guarda la nota. Con el gateway en marcha:

```powershell
$env:MEDICORE_E2E = "1"
backend\.venv\Scripts\python -m pytest -q tests\e2e\test_security.py
```
