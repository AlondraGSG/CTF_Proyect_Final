# medicore-common

Biblioteca interna que compartirán los cinco servicios.

## Estado

Fase 2: el paquete existe y publica `__version__`. Todavía no verifica tokens ni formatea errores.

## Previsto para la fase 3

- Verificación local de JWT RS256.
- Esquema común de errores `application/problem+json`.
- Logger JSON que omite contraseñas, tokens y texto clínico.
- Arranque de OpenTelemetry.

Los servicios la instalarán en su imagen. No es un proceso independiente.
