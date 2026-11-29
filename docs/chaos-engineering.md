# Chaos Engineering

Estado: escenarios definidos. Ninguno se ha instalado ni ejecutado. No hay resultados que reportar.

Chaos Mesh 2.8.8 se instalará en el Minikube local durante la fase 12, y solo después de autorizar cada experimento. Los manifiestos previstos vivirán en `infrastructure/kubernetes/chaos` y no formarán parte del arranque normal.

| Escenario | Recurso previsto | Qué se quiere observar |
|---|---|---|
| Eliminar un Pod | Appointments | El Deployment crea otro y la preparación vuelve. |
| Caída del servicio | Patients | Una cita nueva falla de forma explícita. Lo ya guardado permanece. |
| Latencia | Auth | La validación se acerca al tiempo de espera. |
| Corte hacia RabbitMQ | Broker | La operación queda en base y el outbox reintenta. |
| Reinicio del contenedor | Notifications | Al volver, el consumidor no duplica el evento. |

Antes de cada ejecución se explicará el escenario, el recurso afectado, la condición de seguridad y la vuelta atrás. Los números de recuperación se escribirán después de medirlos.
