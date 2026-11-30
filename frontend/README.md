# Frontend MediCore

Interfaz React, TypeScript y Tailwind. Cubre login, inicio, pacientes, médicos, citas, expedientes, avisos, usuarios y perfil. Los indicadores salen de las API. El menú oculta lo que el rol no puede abrir.

## Estado

La tipografía es DM Sans, empaquetada con la aplicación. El símbolo de la interfaz es el recorte `medicore-logo.png`. El JPEG original no se modificó.

El `Dockerfile` sirve el build estático y ya se construyó con el Compose de la raíz. El gateway de APIs es otro Nginx y vive en `infrastructure/nginx`.

## Comandos

```powershell
npm install
npm test
npm run lint
npm run build
npm run dev
```

Antes de `npm run dev`, `frontend/scripts/dev-apis.ps1` levanta las cinco API en los puertos 8010 a 8014. Node.js 26 LTS. La versión queda registrada en `.nvmrc` y en `package-lock.json`.
