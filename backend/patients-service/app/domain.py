"""Pacientes ficticios. Sin citas ni texto clínico."""

import threading
import unicodedata
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from medicore_common.problems import Problem

CLINIC_TZ = ZoneInfo("America/Mexico_City")


@dataclass
class Patient:
    id: UUID
    code: str
    given_name: str
    family_name: str
    birth_date: date
    sex: str
    phone: str
    email: str | None
    address: str
    status: str
    created_at: datetime
    history: list[dict[str, str]] = field(default_factory=list)


@dataclass
class PatientStore:
    patients: dict[UUID, Patient] = field(default_factory=dict)
    sequence: int = 0
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def create(self, data: dict[str, object], actor_id: UUID | None = None) -> dict[str, object]:
        with self._lock:
            self.sequence += 1
            patient = Patient(
                id=uuid4(),
                code=f"PAC-{self.sequence:05d}",
                given_name=str(data["given_name"]),
                family_name=str(data["family_name"]),
                birth_date=data["birth_date"],  # type: ignore[arg-type]
                sex=str(data["sex"]),
                phone=str(data["phone"]),
                email=data["email"] if data.get("email") else None,  # type: ignore[arg-type]
                address=str(data["address"]),
                status="ACTIVE",
                created_at=datetime.now(UTC),
                history=[{"status": "ACTIVE", "at": datetime.now(UTC).isoformat()}],
            )
            self.patients[patient.id] = patient
            return self.view(patient)

    def list_patients(
        self,
        page: int,
        page_size: int,
        status: str | None,
        query: str | None,
    ) -> dict[str, object]:
        with self._lock:
            rows = list(self.patients.values())
            if status:
                rows = [item for item in rows if item.status == status]
            if query:
                rows = [item for item in rows if _matches(item, query)]
            rows.sort(key=lambda item: item.code)
            return _page([self.view(item) for item in rows], page, page_size)

    def get(self, patient_id: UUID) -> dict[str, object]:
        with self._lock:
            patient = self._find(patient_id)
            return self.view(patient)

    def internal(self, patient_id: UUID) -> dict[str, object]:
        with self._lock:
            patient = self._find(patient_id)
            return {
                "id": str(patient.id),
                "code": patient.code,
                "full_name": f"{patient.given_name} {patient.family_name}",
                "status": patient.status,
            }

    def update(
        self,
        patient_id: UUID,
        data: dict[str, object],
        actor_id: UUID | None = None,
    ) -> dict[str, object]:
        with self._lock:
            patient = self._find(patient_id)
            patient.given_name = str(data["given_name"])
            patient.family_name = str(data["family_name"])
            patient.birth_date = data["birth_date"]  # type: ignore[assignment]
            patient.sex = str(data["sex"])
            patient.phone = str(data["phone"])
            patient.email = str(data["email"]) if data.get("email") else None
            patient.address = str(data["address"])
            return self.view(patient)

    def set_status(
        self,
        patient_id: UUID,
        status: str,
        actor_id: UUID | None = None,
    ) -> dict[str, object]:
        with self._lock:
            patient = self._find(patient_id)
            patient.status = status
            patient.history.append({"status": status, "at": datetime.now(UTC).isoformat()})
            return self.view(patient)

    def view(self, patient: Patient) -> dict[str, object]:
        return {
            "id": str(patient.id),
            "code": patient.code,
            "given_name": patient.given_name,
            "family_name": patient.family_name,
            "full_name": f"{patient.given_name} {patient.family_name}",
            "birth_date": patient.birth_date.isoformat(),
            "sex": patient.sex,
            "phone": patient.phone,
            "email": patient.email,
            "address": patient.address,
            "status": patient.status,
            "created_at": patient.created_at.isoformat(),
        }

    def _find(self, patient_id: UUID) -> Patient:
        patient = self.patients.get(patient_id)
        if patient is None:
            raise Problem(404, "No encontrado", "El paciente no existe.")
        return patient


def _fold(text: str) -> str:
    normalized = unicodedata.normalize("NFD", text.casefold())
    return "".join(char for char in normalized if unicodedata.category(char) != "Mn")


def _matches(patient: Patient, query: str) -> bool:
    haystack = _fold(f"{patient.given_name} {patient.family_name} {patient.code}")
    return _fold(query) in haystack


def _page(items: list[dict[str, object]], page: int, page_size: int) -> dict[str, object]:
    start = (page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "page": page,
        "page_size": page_size,
        "total": len(items),
    }


def clinic_today() -> date:
    return datetime.now(CLINIC_TZ).date()
