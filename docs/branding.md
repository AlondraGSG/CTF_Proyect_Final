# Identidad visual

Estado: el original está conservado. Las variantes optimizadas todavía no se generan. Esa optimización pertenece a la fase 5 y se hará sin redibujar el símbolo.

## Archivo original

`frontend/public/assets/brand/medicore-logo-original.jpg`

Es una copia byte a byte de la imagen entregada por el equipo. Formato JPEG, 1024×571 px. No se recortó, no se reescaló y no se le quitó el fondo.

El símbolo es una M de trazos redondeados que se continúa en una cruz médica, con líneas y nodos de circuito. No incluye la palabra MediCore. El fondo claro está horneado en el JPEG: las esquinas miden entre `#F1F6F7` y `#F2F8F8`. La tinta ocupa cerca del 4,8 % del lienzo.

## Colores medidos

| Muestra | Hex | Papel |
|---|---|---|
| Tinta dominante | `#6A93A4` | Acento |
| Tinta media | `#51768B` | Estados activos |
| Tinta oscura | `#4B6B7A` | Referencia, todavía sin token propio |
| Tinta más oscura | `#3D6577` | Botones e identidad primaria |
| Tinta clara | `#90B1B3` | Resaltes |
| Halo | `#D8E6E8` | Fondos suaves |
| Texto derivado | `#1E333C` | Texto sobre blanco. No está en el JPEG; se oscureció para mejorar el contraste. |
| Superficie | `#F4F8F8` | Fondo de la aplicación, cercano al fondo medido. |

Esos hex también viven en `frontend/src/brand.ts`. La prueba `tests/brand.test.ts` fija los cuatro tokens principales.

## Variantes que faltan

- `medicore-logo.png`, con márgenes vacíos recortados y proporción intacta.
- `medicore-logo-light.png` y, si hace falta, `medicore-logo-dark.png`.
- PNG con fondo transparente, solo si el degradado y el halo sobreviven.
- `medicore-favicon.png`.

Mientras no existan, la pestaña del navegador usa el JPEG original. Si una variante altera el símbolo, se detiene y se pide autorización.

## Dónde aparecerá

Login, barra lateral, carga inicial, página 404, documentación, presentación, README y favicon. En la fase 2 el JPEG ya se ve en la pantalla de esqueleto y en este repositorio. La tipografía autoalojada DM Sans queda para la fase 5. Hoy la interfaz usa Segoe UI y la pila sans-serif del sistema para no depender de una CDN.
