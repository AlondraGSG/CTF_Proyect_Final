# Experimentos de Chaos Mesh

Chaos Mesh 2.8.8 está instalado en el namespace `chaos-mesh` del Minikube local. Esta carpeta no se aplica con `kubectl apply -k infrastructure/kubernetes/base`.

Los valores de Helm están en `values.yaml`: runtime containerd, sin tablero y sin servidor DNS. El chart, por defecto, usa `gcr.io/google-containers/pause:latest` para la caída de un pod. Esa imagen no está en el nodo y la política es `Never`, así que el experimento de Patients reinició el contenedor en lugar de dejarlo en pausa.

Cada archivo se aplica solo, se mide y se borra:

```powershell
kubectl apply -f infrastructure/kubernetes/chaos/01-appointments-pod-kill.yaml
kubectl delete -f infrastructure/kubernetes/chaos/01-appointments-pod-kill.yaml
```

Los cinco escenarios ya se ejecutaron y se retiraron. Los números están en `docs/chaos-engineering.md`. No dejes un experimento aplicado: el controlador puede volver a inyectarlo.
