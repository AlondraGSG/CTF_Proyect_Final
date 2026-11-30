# Chaos Engineering

Estado: Chaos Mesh 2.8.8 está instalado en el Minikube local y los cinco escenarios se ejecutaron el 29 de noviembre de 2026. Cada experimento se borró al terminar la medición. No queda ningún `PodChaos` ni `NetworkChaos`.

La instalación no entra en `kubectl apply -k infrastructure/kubernetes/base`. Se hizo con Helm 3.17.4:

```powershell
helm install chaos-mesh chaos-mesh/chaos-mesh --namespace chaos-mesh --create-namespace --version 2.8.8 --values infrastructure/kubernetes/chaos/values.yaml
```

El chart quedó en el namespace `chaos-mesh`, con el daemon sobre el socket de containerd y sin tablero ni servidor DNS. El controlador sigue instalado y en reposo. Los manifiestos de experimento están en `infrastructure/kubernetes/chaos` y se aplican de uno en uno.

| Escenario | Recurso | Seguridad | Vuelta atrás | Resultado medido |
|---|---|---|---|---|
| Eliminar un pod | Appointments | Un solo pod, el Deployment lo reemplaza | Se borra el `PodChaos` | El pod nuevo quedó `1/1` a los 12.5 s y `GET /api/appointments` respondió 200. |
| Caída del servicio | Patients | La cita no se guarda si Patients no responde | Se borra el `PodChaos`; el contenedor vuelve a su imagen | `POST /api/appointments` respondió 503 en 82 ms. El paciente ya guardado siguió igual. |
| Latencia | Auth | La demora es temporal y se retira al borrar el recurso | Se borra el `NetworkChaos` | 1500 ms llevó el login al 504 del gateway. 700 ms dejó el login en 200 a los 6.2 s y la validación de la cita agotó su espera de 2 s. |
| Corte hacia RabbitMQ | Appointments hacia RabbitMQ | La escritura en Postgres no depende del broker | La duración y el borrado retiran el corte | La cita respondió 201 y el outbox se publicó 2.14 s después. |
| Reinicio del contenedor | Notifications | El aviso ya aplicado queda marcado | El Deployment reinicia el contenedor y se borra el `PodChaos` | Volvió a estar listo a los 9.8 s. No hubo avisos duplicados. |

## 1. Eliminar el pod de citas

Se aplicó `01-appointments-pod-kill.yaml`. Chaos Mesh eliminó `appointments-7d7b4b449c-86jt8`. El Deployment creó `appointments-7d7b4b449c-kqbvb`, que pasó a `1/1 Running` a los 12516 ms. Después del borrado del experimento, `GET /api/appointments` respondió 200.

## 2. Patients no responde

Se aplicó `02-patients-pod-failure.yaml`. El chart intenta sustituir el contenedor por `gcr.io/google-containers/pause:latest` con política `Never`. Esa imagen no está en el nodo, así que kubelet registró `ErrImageNeverPull` y reinició el contenedor de Patients. El efecto observado fue el mismo que una caída: Patients dejó de aceptar conexiones.

Con el experimento inyectado, crear la cita de Nora Minikube con Elena Ríos el 1 de diciembre de 2026 a las 09:00 respondió:

```json
{"title":"Dependencia no disponible","status":503,"detail":"No se pudo consultar el paciente."}
```

El gateway tardó 0.081518 s. El log del servicio anotó 81.92 ms. La lista de citas seguía en total 0. Consultar el paciente por el gateway respondió 502 mientras el contenedor estaba caído. Tras borrar el experimento, el pod volvió a estar listo y `GET /api/patients/146d9d6c-e056-42f6-b0e1-0a9ae75b7fa0` respondió 200: `PAC-00001`, Nora Minikube, estado `ACTIVE`. La primera recuperación, medida desde el borrado hasta el pod listo, tardó 6792 ms. El contenedor acumuló 3 reinicios por las repeticiones de esta prueba.

## 3. Latencia en Auth

El cliente de citas espera 2 s para confirmar la cuenta. El gateway espera 10 s. La sonda de Auth espera 1 s.

Un `NetworkChaos` con dirección `both` y sin destino fue rechazado por el webhook. El script de esa prueba siguió adelante sin demora: el login respondió 200 en 0.585669 s y 0.499214 s, y creó la cita `caos-latencia` (`f870ea05-1047-424c-a6c1-9d2eca2aaf7e`) con 201 en 0.283278 s. Esa fila es una cita normal, no una medición de latencia.

Con dirección `to` y 1500 ms, el login de administración pasó de 200 en 0.610512 s a 504 en 11.575129 s y 11.584222 s. La sonda de vida agotó su espera y kubelet reinició Auth una vez. Al borrar el experimento, el login volvió a 200 en 0.726508 s.

El manifiesto quedó en 700 ms para permanecer bajo la sonda. Con esa demora, el login del médico pasó de 200 en 0.531515 s a 200 en 6.195868 s. Crear otra cita, usando un token obtenido antes de la demora, respondió 401 en 2.736950 s en el gateway y 2714.15 ms en el servicio, con el detalle «No se pudo confirmar la cuenta.» Esa segunda alta no se guardó. El reinicio de Auth no aumentó: seguía en 1. Al borrar el experimento, el login del médico volvió a 200 en 0.562650 s.

## 4. Corte entre citas y RabbitMQ

Antes del corte, el outbox de citas no tenía filas sin publicar. Se aplicó `04-appointments-rabbit-partition.yaml`. Crear la cita `caos-rabbit` respondió 201 en 0.279780 s, con id `99899260-0ad2-4883-b41b-49d6c8a34a62`. En ese momento había 1 fila de outbox sin `published_at`.

La fila `appointment.created` `7b6aebea-f848-453d-91b6-be1c76abb219` se creó a las 01:37:37.715360 UTC y se publicó a las 01:37:39.854746 UTC. La espera fue 2.139386 s. La fila anterior, con el broker alcanzable, había tardado 0.121736 s. Al retirar el corte, las filas sin publicar volvieron a 0. Notifications guardó dos avisos de ese evento, uno para el médico y otro para quien creó la cita, a las 01:37:40 UTC.

## 5. Reinicio de Notifications

Antes del corte había 5 avisos, 3 eventos procesados y 0 pares duplicados de `event_id` y destinatario. Se aplicó `05-notifications-container-kill.yaml`. El contenedor pasó de 0 a 1 reinicio y el pod volvió a `1/1` a los 9794 ms. Los conteos siguieron en 5 avisos, 3 eventos procesados y 0 duplicados.

Con el consumidor ya reiniciado se creó la cita `caos-reinicio`, id `a010e24a-20b9-487e-a0e6-0fcb103a65a4`, en 0.234100 s. Los avisos pasaron de 5 a 7 y los eventos procesados de 3 a 4. Los pares duplicados siguieron en 0. El evento del corte anterior no se volvió a insertar.

## Lo que queda en la base

Las citas `caos-latencia`, `caos-rabbit` y `caos-reinicio` son filas reales de la agenda del 1 de diciembre de 2026, a las 09:30, 10:00 y 10:30, hora de la clínica. La de las 09:30 se guardó cuando el experimento de latencia fue rechazado. Patients conserva a Nora Minikube. Auth conserva el reinicio de esa prueba y Patients los tres reinicios del experimento de caída. No hay experimentos aplicados.
