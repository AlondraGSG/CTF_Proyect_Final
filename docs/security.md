# Seguridad

Estado: decisiones de diseño. Argon2, JWT, RBAC y la auditoría todavía no están en el código. La fase 8 los valida.

## Controles decididos

- Las contraseñas se guardarán solo como hash Argon2, con `argon2-cffi` 25.1.0.
- El access token RS256 durará 15 minutos y no llevará datos clínicos.
- El refresh será opaco, durará 7 días, se almacenará hasheado y rotará en cada uso.
- Auth conservará la clave privada. Los demás servicios verificarán con la clave pública.
- Un usuario no podrá cambiar su propio rol.
- Las cuentas inactivas no podrán iniciar sesión.
- Cada servicio volverá a autorizar la operación. Nginx no será la única barrera.
- Las rutas `/internal` no se publicarán en el gateway.
- Los logs JSON omitirán contraseñas, tokens, notas, síntomas y diagnósticos.
- El administrador verá metadatos del expediente y no el contenido clínico.
- El recepcionista no tendrá lectura clínica.
- `.env` permanece fuera de Git. `.env.example` solo trae valores ilustrativos.
- En Kubernetes los secretos irán en Secrets. Esos manifiestos todavía no existen.

## Lo que ya queda protegido en el repositorio

`.gitignore` excluye `.env`. No hay claves RSA, tokens ni contraseñas de un entorno real. Las contraseñas de demostración del ejemplo usan el dominio `medicore.example` y el texto `Medicore-*-Demo-2026`.

## Pendiente de prueba

No hay pruebas de autenticación ni de permisos. Sería incorrecto tratar esta fase como una validación de seguridad.
