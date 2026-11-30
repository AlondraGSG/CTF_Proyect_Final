# Identidad visual

Estado: el original sigue intacto. La interfaz usa un recorte con el fondo claro. No hay variante oscura.

## Archivo original

`frontend/public/assets/brand/medicore-logo-original.jpg`

Es una copia byte a byte de la imagen entregada por el equipo. Formato JPEG, 1024×571 px. No se recortó, no se reescaló y no se le quitó el fondo.

El símbolo es una M de trazos redondeados que se continúa en una cruz médica, con líneas y nodos de circuito. No incluye la palabra MediCore.

## Variantes

| Archivo | Qué es |
|---|---|
| `medicore-logo.png` | Mismos píxeles, con los márgenes vacíos recortados. Fondo claro conservado. |
| `medicore-logo-light.png` | La misma imagen, para superficies claras. |
| `medicore-favicon.png` | El recorte centrado en un cuadrado de 64 px. |

`frontend/scripts/optimize_logo.py` genera esas tres a partir del JPEG. No redibuja trazos.

Se probó un fondo transparente. El halo claro está mezclado con el símbolo y el recorte dejó manchas blancas sobre fondo oscuro. Por eso no existe `medicore-logo-dark.png`. Una versión oscura pediría redibujar el halo, y eso no se hace sin autorización.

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

Esos hex también viven en `frontend/src/brand.ts`. La prueba `tests/brand.test.ts` fija los cuatro tokens principales. Éxito `#2F7D6D`, aviso `#C48A2A` y peligro `#B4454E` son estados, separados de la marca.

## Dónde aparece

Login, barra lateral, carga inicial, página 404, este documento y el README. El favicon es `medicore-favicon.png`. La tipografía de la interfaz es DM Sans, autoalojada con `@fontsource/dm-sans`. La presentación académica sigue en la fase 13.
