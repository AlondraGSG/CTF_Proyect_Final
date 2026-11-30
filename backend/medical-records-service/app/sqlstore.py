"""Expediente en PostgreSQL."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.directory import RemoteDirectory
from app.models import (
    AccessAuditRow,
    DiagnosisRow,
    EntryRow,
    GrantRow,
    OutboxRow,
    PendingGrantRow,
    ProcessedEventRow,
    RecordRow,
    SymptomRow,
)
from medicore_common.outbox import add_outbox, remember
from medicore_common.problems import Problem


class SqlRecordStore:
    def __init__(self, factory: sessionmaker[Session], directory: RemoteDirectory) -> None:
        self.factory = factory
        self.directory = directory

    def create(self, patient_id: UUID, doctor_id: UUID) -> dict[str, object]:
        self.directory.require_active_doctor(doctor_id)
        code, name = self.directory.require_active_patient(patient_id)
        with self.factory() as session:
            existing = session.scalar(select(RecordRow).where(RecordRow.patient_id == patient_id))
            if existing is not None:
                raise Problem(409, "Conflicto", "Ese paciente ya tiene expediente.")
            record = RecordRow(
                id=uuid4(),
                patient_id=patient_id,
                patient_code=code,
                patient_name=name,
                responsible_doctor_id=doctor_id,
                created_at=datetime.now(UTC),
            )
            session.add(record)
            session.flush()
            session.add(
                GrantRow(
                    record_id=record.id,
                    doctor_id=doctor_id,
                    level="WRITE",
                    source="responsible",
                )
            )
            pending = session.scalars(
                select(PendingGrantRow).where(PendingGrantRow.patient_id == patient_id)
            ).all()
            for item in pending:
                self._merge(
                    session,
                    record.id,
                    item.doctor_id,
                    "READ",
                    "appointment",
                    item.appointment_id,
                )
                session.delete(item)
            add_outbox(
                session,
                OutboxRow,
                "medical_record.created",
                "medical-records-service",
                {
                    "record_id": str(record.id),
                    "patient_id": str(patient_id),
                    "responsible_doctor_id": str(doctor_id),
                    "recipient_ids": [str(doctor_id)],
                },
            )
            self._audit(session, str(doctor_id), "create_record", str(record.id))
            view = self.metadata(session, record)
            session.commit()
            return view

    def list_records(
        self,
        actor_id: UUID,
        actor_role: str,
        page: int,
        page_size: int,
    ) -> dict[str, object]:
        self._reject_reception(actor_role)
        with self.factory() as session:
            rows = [
                record
                for record in session.scalars(select(RecordRow).order_by(RecordRow.created_at))
                if self._can_read(session, record, actor_id, actor_role)
            ]
            start = (page - 1) * page_size
            items = [self.metadata(session, record) for record in rows[start : start + page_size]]
            return {"items": items, "page": page, "page_size": page_size, "total": len(rows)}

    def get(self, record_id: UUID, actor_id: UUID, actor_role: str) -> dict[str, object]:
        self._reject_reception(actor_role)
        with self.factory() as session:
            record = self._readable(session, record_id, actor_id, actor_role)
            return self.metadata(session, record)

    def by_patient_id(self, patient_id: UUID, actor_id: UUID, actor_role: str) -> dict[str, object]:
        self._reject_reception(actor_role)
        with self.factory() as session:
            record = session.scalar(select(RecordRow).where(RecordRow.patient_id == patient_id))
            if record is None or not self._can_read(session, record, actor_id, actor_role):
                return {"items": [], "page": 1, "page_size": 20, "total": 0}
            return {
                "items": [self.metadata(session, record)],
                "page": 1,
                "page_size": 20,
                "total": 1,
            }

    def add_entry(
        self,
        record_id: UUID,
        author_id: UUID,
        note: str,
        symptoms: list[str],
        diagnoses: list[str],
    ) -> dict[str, object]:
        with self.factory() as session:
            if self._level(session, record_id, author_id) != "WRITE":
                raise Problem(404, "No encontrado", "El expediente no existe.")
            entry = EntryRow(
                id=uuid4(),
                record_id=record_id,
                author_id=author_id,
                note=note,
                created_at=datetime.now(UTC),
            )
            session.add(entry)
            session.flush()
            for position, text in enumerate(symptoms):
                session.add(SymptomRow(entry_id=entry.id, position=position, text=text))
            for position, text in enumerate(diagnoses):
                session.add(DiagnosisRow(entry_id=entry.id, position=position, text=text))
            self._audit(session, str(author_id), "add_entry", str(record_id))
            view = self._entry_view(session, entry)
            session.commit()
            return view

    def list_entries(self, record_id: UUID, actor_id: UUID, actor_role: str) -> dict[str, object]:
        self._reject_reception(actor_role)
        if actor_role == "ADMIN":
            raise Problem(403, "Prohibido", "El administrador no recibe el contenido clínico.")
        with self.factory() as session:
            if self._level(session, record_id, actor_id) is None:
                raise Problem(404, "No encontrado", "El expediente no existe.")
            entries = session.scalars(
                select(EntryRow)
                .where(EntryRow.record_id == record_id)
                .order_by(EntryRow.created_at)
            ).all()
            self._audit(session, str(actor_id), "read_entries", str(record_id))
            view = {"items": [self._entry_view(session, entry) for entry in entries]}
            session.commit()
            return view

    def grant(
        self,
        record_id: UUID,
        actor_id: UUID,
        actor_role: str,
        doctor_id: UUID,
        level: str,
    ) -> dict[str, object]:
        self.directory.require_active_doctor(doctor_id)
        with self.factory() as session:
            record = session.get(RecordRow, record_id)
            if record is None:
                raise Problem(404, "No encontrado", "El expediente no existe.")
            if actor_role != "ADMIN" and self._level(session, record_id, actor_id) != "WRITE":
                raise Problem(
                    403,
                    "Prohibido",
                    "Solo el responsable o un administrador concede acceso.",
                )
            self._merge(session, record_id, doctor_id, level, "grant", None)
            self._audit(session, str(actor_id), "grant", str(record_id))
            view = self.metadata(session, record)
            session.commit()
            return view

    def project_appointment(
        self,
        patient_id: UUID,
        doctor_id: UUID,
        appointment_id: UUID,
    ) -> dict[str, str]:
        with self.factory() as session:
            status = self._project(session, patient_id, doctor_id, appointment_id)
            session.commit()
            return {"status": status}

    def apply_appointment_event(self, message: dict[str, object]) -> None:
        payload = message.get("payload")
        if not isinstance(payload, dict):
            return
        event_id = UUID(str(message["event_id"]))
        with self.factory() as session:
            if not remember(session, ProcessedEventRow, event_id, str(message["event_type"])):
                session.commit()
                return
            self._project(
                session,
                UUID(str(payload["patient_id"])),
                UUID(str(payload["doctor_id"])),
                UUID(str(payload["appointment_id"])),
            )
            session.commit()

    def metadata(self, session: Session, record: RecordRow) -> dict[str, object]:
        count = len(
            session.scalars(select(EntryRow.id).where(EntryRow.record_id == record.id)).all()
        )
        return {
            "id": str(record.id),
            "patient_id": str(record.patient_id),
            "patient_code": record.patient_code,
            "patient_name": record.patient_name,
            "responsible_doctor_id": str(record.responsible_doctor_id),
            "created_at": record.created_at.isoformat(),
            "status": "OPEN",
            "entry_count": count,
        }

    def _project(
        self,
        session: Session,
        patient_id: UUID,
        doctor_id: UUID,
        appointment_id: UUID,
    ) -> str:
        record = session.scalar(select(RecordRow).where(RecordRow.patient_id == patient_id))
        if record is None:
            session.merge(
                PendingGrantRow(
                    patient_id=patient_id,
                    doctor_id=doctor_id,
                    appointment_id=appointment_id,
                )
            )
            return "pending"
        self._merge(session, record.id, doctor_id, "READ", "appointment", appointment_id)
        return "applied"

    def _merge(
        self,
        session: Session,
        record_id: UUID,
        doctor_id: UUID,
        level: str,
        source: str,
        appointment_id: UUID | None,
    ) -> None:
        current = session.get(GrantRow, (record_id, doctor_id))
        if current is not None and current.level == "WRITE":
            return
        if current is None:
            session.add(
                GrantRow(
                    record_id=record_id,
                    doctor_id=doctor_id,
                    level=level,
                    source=source,
                    appointment_id=appointment_id,
                )
            )
            return
        current.level = level
        current.source = source
        current.appointment_id = appointment_id

    def _level(self, session: Session, record_id: UUID, doctor_id: UUID) -> str | None:
        grant = session.get(GrantRow, (record_id, doctor_id))
        if grant is None:
            return None
        return grant.level

    def _can_read(
        self,
        session: Session,
        record: RecordRow,
        actor_id: UUID,
        actor_role: str,
    ) -> bool:
        if actor_role == "ADMIN":
            return True
        return self._level(session, record.id, actor_id) is not None

    def _readable(
        self,
        session: Session,
        record_id: UUID,
        actor_id: UUID,
        actor_role: str,
    ) -> RecordRow:
        record = session.get(RecordRow, record_id)
        if record is None or not self._can_read(session, record, actor_id, actor_role):
            raise Problem(404, "No encontrado", "El expediente no existe.")
        return record

    def _entry_view(self, session: Session, entry: EntryRow) -> dict[str, object]:
        symptoms = session.scalars(
            select(SymptomRow).where(SymptomRow.entry_id == entry.id).order_by(SymptomRow.position)
        ).all()
        diagnoses = session.scalars(
            select(DiagnosisRow)
            .where(DiagnosisRow.entry_id == entry.id)
            .order_by(DiagnosisRow.position)
        ).all()
        return {
            "id": str(entry.id),
            "author_id": str(entry.author_id),
            "note": entry.note,
            "symptoms": [item.text for item in symptoms],
            "diagnoses": [item.text for item in diagnoses],
            "created_at": entry.created_at.isoformat(),
        }

    def _audit(self, session: Session, actor_id: str, action: str, resource: str) -> None:
        session.add(
            AccessAuditRow(
                actor_id=actor_id,
                action=action,
                resource=resource,
                at=datetime.now(UTC),
            )
        )

    def _reject_reception(self, actor_role: str) -> None:
        if actor_role == "RECEPTIONIST":
            raise Problem(403, "Prohibido", "Recepción no consulta expedientes.")
