"""Consultas internas a Auth y Patients."""

from dataclasses import dataclass
from uuid import UUID

import httpx

from medicore_common.problems import Problem


@dataclass(frozen=True)
class DoctorSnapshot:
    id: UUID
    full_name: str
    status: str


@dataclass(frozen=True)
class PatientSnapshot:
    id: UUID
    code: str
    full_name: str
    status: str


class RemoteDirectory:
    """Valida médico y paciente por HTTP. Un reintento solo si la red falla."""

    def __init__(
        self,
        auth_base_url: str,
        patients_base_url: str,
        internal_token: str,
        client: httpx.Client,
    ) -> None:
        self.auth_base_url = auth_base_url
        self.patients_base_url = patients_base_url
        self.headers = {"X-Internal-Token": internal_token}
        self.client = client

    def doctor(self, doctor_id: UUID) -> DoctorSnapshot:
        if not self.auth_base_url:
            raise Problem(503, "No listo", "AUTH_BASE_URL no está configurada.")
        body = self._get(f"{self.auth_base_url}/internal/users/{doctor_id}", "el médico")
        if body.get("role") != "DOCTOR" or body.get("status") != "ACTIVE":
            raise Problem(422, "Solicitud inválida", "El médico no está activo.")
        return DoctorSnapshot(
            id=doctor_id,
            full_name=str(body["full_name"]),
            status=str(body["status"]),
        )

    def patient(self, patient_id: UUID) -> PatientSnapshot:
        if not self.patients_base_url:
            raise Problem(503, "No listo", "PATIENTS_BASE_URL no está configurada.")
        body = self._get(
            f"{self.patients_base_url}/internal/patients/{patient_id}",
            "el paciente",
        )
        if body.get("status") != "ACTIVE":
            raise Problem(422, "Solicitud inválida", "El paciente no está activo.")
        return PatientSnapshot(
            id=patient_id,
            code=str(body["code"]),
            full_name=str(body["full_name"]),
            status=str(body["status"]),
        )

    def _get(self, url: str, label: str) -> dict[str, object]:
        response: httpx.Response | None = None
        for attempt in range(2):
            try:
                response = self.client.get(url, headers=self.headers)
                break
            except httpx.TransportError as exc:
                if attempt == 1:
                    raise Problem(
                        503,
                        "Dependencia no disponible",
                        f"No se pudo consultar {label}.",
                    ) from exc
        if response is None:
            raise Problem(503, "Dependencia no disponible", f"No se pudo consultar {label}.")
        if response.status_code == 404:
            raise Problem(422, "Solicitud inválida", f"No existe {label}.")
        if response.status_code != 200:
            raise Problem(503, "Dependencia no disponible", f"La consulta de {label} falló.")
        data = response.json()
        if not isinstance(data, dict):
            raise Problem(503, "Dependencia no disponible", f"La respuesta de {label} no sirve.")
        return data
