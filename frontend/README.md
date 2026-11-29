# Frontend MediCore

Interfaz React, TypeScript y Vite. En la fase 2 muestra una pantalla de esqueleto con el logotipo oficial y los colores medidos de esa imagen.

## Estado

Instalado y comprobable en local: compilación, prueba de la paleta y lint. Las páginas de producto (login, dashboard, pacientes, citas, expedientes) llegan en la fase 5.

El `Dockerfile` sirve el build estático. Su construcción se valida en la fase 7. El gateway de APIs es otro Nginx y vive en `infrastructure/nginx`.

## Comandos

```powershell
npm install
npm test
npm run lint
npm run build
npm run dev
```

Node.js 26 LTS. La versión queda registrada en `.nvmrc` y en `package-lock.json`.
