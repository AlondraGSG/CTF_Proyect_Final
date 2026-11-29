# Observabilidad

Estado: stack elegido e instalado en ninguna parte. La integración es la fase 10.

| Pieza | Versión prevista | Uso |
|---|---|---|
| Prometheus | 3.16.0 | Tasa, latencia, errores y salud HTTP. |
| Grafana OSS | 13.3.2 | Tableros de servicios, CPU, memoria, latencia, errores y tráfico. |
| OpenTelemetry Collector | 0.166.0 | Recepción OTLP y entrega de trazas. |
| Jaeger | 2.23.0 | Recorrido de una solicitud entre servicios. |

Los servicios escribirán logs JSON por la salida estándar. Esos logs todavía no están implementados. Cuando existan, una cita creada deberá verse como un trazo que cruza Nginx, Appointments, Auth y Patients.

Las carpetas `monitoring/prometheus`, `monitoring/grafana`, `monitoring/jaeger` y `monitoring/otel` reservan el lugar de la configuración. No contienen un despliegue funcional.
