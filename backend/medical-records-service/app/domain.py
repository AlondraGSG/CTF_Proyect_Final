"""Expediente clínico. El administrador ve metadatos; el recepcionista no entra."""

import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

from app.directory import RemoteDirectory
from medicore_common.problems import Problem


@dataclass
class Entry:
    id: UUID
    author_id: UUID
    note: str
    symptoms: list[str]
    diagnoses: list[str]
    created_at: datetime


@dataclass
class Grant:
    doctor_id: UUID
    level: str
    source: str
    appointment_id: UUID | None = None


@dataclass
class Record:
    id: UUID
    patient_id: UUID
    patient_code: str
    patient_name: str
    responsible_doctor_id: UUID
    created_at: datetime
    entries: list[Entry] = field(default_factory=list)
    grants: dict[UUID, Grant] = field(default_factory=dict)


@dataclass
class PendingGrant:
    patient_id: UUID
    doctor_id: UUID
    appointment_id: UUID


@dataclass
class AccessAudit:
    actor_id: str
    action: str
    resource: str
    at: datetime


@dataclass
class RecordStore:
    directory: RemoteDirectory
    records: dict[UUID, Record] = field(default_factory=dict)
    by_patient: dict[UUID, UUID] = field(default_factory=dict)
    pending: dict[tuple[UUID, UUID, UUID], PendingGrant] = field(default_factory=dict)
    audit: list[AccessAudit] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def create(self, patient_id: UUID, doctor_id: UUID) -> dict[str, object]:
        self.directory.require_active_doctor(doctor_id)
        code, name = self.directory.require_active_patient(patient_id)
        with self._lock:
            if patient_id in self.by_patient:
                raise Problem(409, "Conflicto", "Ese paciente ya tiene expediente.")
            record = Record(
                id=uuid4(),
                patient_id=patient_id,
                patient_code=code,
                patient_name=name,
                responsible_doctor_id=doctor_id,
                created_at=datetime.now(UTC),
            )
            record.grants[doctor_id] = Grant(doctor_id, "WRITE", "responsible")
            for key, item in list(self.pending.items()):
                if item.patient_id == patient_id:
                    self._merge_grant(
                        record,
                        item.doctor_id,
                        "READ",
                        "appointment",
                        item.appointment_id,
                    )
                    del self.pending[key]
            self.records[record.id] = record
            self.by_patient[patient_id] = record.id
            self._audit(str(doctor_id), "create_record", str(record.id))
            return self.metadata(record)

    def list_records(
        self,
        actor_id: UUID,
        actor_role: str,
        page: int,
        page_size: int,
    ) -> dict[str, object]:
        self._reject_reception(actor_role)
        with self._lock:
            rows = [
                record
                for record in self.records.values()
                if self._can_read(record, actor_id, actor_role)
            ]
            rows.sort(key=lambda record: record.created_at)
            return _page([self.metadata(record) for record in rows], page, page_size)

    def get(self, record_id: UUID, actor_id: UUID, actor_role: str) -> dict[str, object]:
        self._reject_reception(actor_role)
        with self._lock:
            record = self._readable(record_id, actor_id, actor_role)
            return self.metadata(record)

    def by_patient_id(self, patient_id: UUID, actor_id: UUID, actor_role: str) -> dict[str, object]:
        self._reject_reception(actor_role)
        with self._lock:
            record_id = self.by_patient.get(patient_id)
            if record_id is None:
                return {"items": [], "page": 1, "page_size": 20, "total": 0}
            record = self.records[record_id]
            if not self._can_read(record, actor_id, actor_role):
                return {"items": [], "page": 1, "page_size": 20, "total": 0}
            return {"items": [self.metadata(record)], "page": 1, "page_size": 20, "total": 1}

    def add_entry(
        self,
        record_id: UUID,
        author_id: UUID,
        note: str,
        symptoms: list[str],
        diagnoses: list[str],
    ) -> dict[str, object]:
        with self._lock:
            record = self.records.get(record_id)
            if record is None or self._level(record, author_id) != "WRITE":
                raise Problem(404, "No encontrado", "El expediente no existe.")
            entry = Entry(
                id=uuid4(),
                author_id=author_id,
                note=note,
                symptoms=symptoms,
                diagnoses=diagnoses,
                created_at=datetime.now(UTC),
            )
            record.entries.append(entry)
            self._audit(str(author_id), "add_entry", str(record_id))
            return self.entry_view(entry)

    def list_entries(self, record_id: UUID, actor_id: UUID, actor_role: str) -> dict[str, object]:
        self._reject_reception(actor_role)
        if actor_role == "ADMIN":
            raise Problem(403, "Prohibido", "El administrador no recibe el contenido clínico.")
        with self._lock:
            record = self.records.get(record_id)
            if record is None or self._level(record, actor_id) is None:
                raise Problem(404, "No encontrado", "El expediente no existe.")
            self._audit(str(actor_id), "read_entries", str(record_id))
            return {"items": [self.entry_view(entry) for entry in record.entries]}

    def grant(
        self,
        record_id: UUID,
        actor_id: UUID,
        actor_role: str,
        doctor_id: UUID,
        level: str,
    ) -> dict[str, object]:
        self.directory.require_active_doctor(doctor_id)
        with self._lock:
            record = self.records.get(record_id)
            if record is None:
                raise Problem(404, "No encontrado", "El expediente no existe.")
            if actor_role != "ADMIN" and self._level(record, actor_id) != "WRITE":
                raise Problem(
                    403,
                    "Prohibido",
                    "Solo el responsable o un administrador concede acceso.",
                )
            self._merge_grant(record, doctor_id, level, "grant", None)
            self._audit(str(actor_id), "grant", str(record_id))
            return self.metadata(record)

    def project_appointment(
        self,
        patient_id: UUID,
        doctor_id: UUID,
        appointment_id: UUID,
    ) -> dict[str, str]:
        with self._lock:
            key = (patient_id, doctor_id, appointment_id)
            record_id = self.by_patient.get(patient_id)
            if record_id is None:
                self.pending[key] = PendingGrant(patient_id, doctor_id, appointment_id)
                return {"status": "pending"}
            record = self.records[record_id]
            self._merge_grant(record, doctor_id, "READ", "appointment", appointment_id)
            self.pending.pop(key, None)
            return {"status": "applied"}

    def metadata(self, record: Record) -> dict[str, object]:
        return {
            "id": str(record.id),
            "patient_id": str(record.patient_id),
            "patient_code": record.patient_code,
            "patient_name": record.patient_name,
            "responsible_doctor_id": str(record.responsible_doctor_id),
            "created_at": record.created_at.isoformat(),
            "status": "OPEN",
            "entry_count": len(record.entries),
        }

    def entry_view(self, entry: Entry) -> dict[str, object]:
        return {
            "id": str(entry.id),
            "author_id": str(entry.author_id),
            "note": entry.note,
            "symptoms": entry.symptoms,
            "diagnoses": entry.diagnoses,
            "created_at": entry.created_at.isoformat(),
        }

    def _merge_grant(
        self,
        record: Record,
        doctor_id: UUID,
        level: str,
        source: str,
        appointment_id: UUID | None,
    ) -> None:
        current = record.grants.get(doctor_id)
        if current is not None and current.level == "WRITE":
            return
        record.grants[doctor_id] = Grant(doctor_id, level, source, appointment_id)

    def _level(self, record: Record, doctor_id: UUID) -> str | None:
        grant = record.grants.get(doctor_id)
        if grant is None:
            return None
        return grant.level

    def _can_read(self, record: Record, actor_id: UUID, actor_role: str) -> bool:
        if actor_role == "ADMIN":
            return True
        return self._level(record, actor_id) is not None

    def _readable(self, record_id: UUID, actor_id: UUID, actor_role: str) -> Record:
        record = self.records.get(record_id)
        if record is None or not self._can_read(record, actor_id, actor_role):
            raise Problem(404, "No encontrado", "El expediente no existe.")
        return record

    def _audit(self, actor_id: str, action: str, resource: str) -> None:
        self.audit.append(
            AccessAudit(actor_id=actor_id, action=action, resource=resource, at=datetime.now(UTC))
        )

    def _reject_reception(self, actor_role: str) -> None:
        if actor_role == "RECEPTIONIST":
            raise Problem(403, "Prohibido", "Recepción no consulta expedientes.")


def _page(items: list[dict[str, object]], page: int, page_size: int) -> dict[str, object]:
    start = (page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "page": page,
        "page_size": page_size,
        "total": len(items),
    }
