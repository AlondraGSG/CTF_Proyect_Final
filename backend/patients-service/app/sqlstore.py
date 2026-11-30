"""Pacientes en PostgreSQL y outbox de patient.created / patient.updated."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import or_, select, text
from sqlalchemy.orm import Session, sessionmaker

from app.domain import _fold, _page
from app.models import OutboxRow, PatientRow, StatusHistoryRow
from medicore_common.outbox import add_outbox
from medicore_common.problems import Problem


class SqlPatientStore:
    def __init__(self, factory: sessionmaker[Session]) -> None:
        self.factory = factory

    def create(self, data: dict[str, object], actor_id: UUID | None = None) -> dict[str, object]:
        with self.factory() as session:
            number = session.scalar(text("SELECT nextval('patient_code_seq')"))
            patient = PatientRow(
                id=uuid4(),
                code=f"PAC-{int(number):05d}",
                given_name=str(data["given_name"]),
                family_name=str(data["family_name"]),
                search_name=_fold(f"{data['given_name']} {data['family_name']}"),
                birth_date=data["birth_date"],  # type: ignore[arg-type]
                sex=str(data["sex"]),
                phone=str(data["phone"]),
                email=str(data["email"]) if data.get("email") else None,
                address=str(data["address"]),
                status="ACTIVE",
                created_at=datetime.now(UTC),
            )
            session.add(patient)
            session.add(
                StatusHistoryRow(patient_id=patient.id, status="ACTIVE", at=patient.created_at)
            )
            add_outbox(
                session,
                OutboxRow,
                "patient.created",
                "patients-service",
                self._event_payload(patient, actor_id),
            )
            view = self.view(patient)
            session.commit()
            return view

    def list_patients(
        self,
        page: int,
        page_size: int,
        status: str | None,
        query: str | None,
    ) -> dict[str, object]:
        with self.factory() as session:
            statement = select(PatientRow)
            if status:
                statement = statement.where(PatientRow.status == status)
            if query:
                folded = _fold(query)
                statement = statement.where(
                    or_(
                        PatientRow.search_name.contains(folded),
                        PatientRow.code.contains(query.upper()),
                    )
                )
            rows = session.scalars(statement.order_by(PatientRow.code)).all()
            return _page([self.view(item) for item in rows], page, page_size)

    def get(self, patient_id: UUID) -> dict[str, object]:
        with self.factory() as session:
            return self.view(self._find(session, patient_id))

    def internal(self, patient_id: UUID) -> dict[str, object]:
        with self.factory() as session:
            patient = self._find(session, patient_id)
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
        with self.factory() as session:
            patient = self._find(session, patient_id)
            patient.given_name = str(data["given_name"])
            patient.family_name = str(data["family_name"])
            patient.search_name = _fold(f"{patient.given_name} {patient.family_name}")
            patient.birth_date = data["birth_date"]  # type: ignore[assignment]
            patient.sex = str(data["sex"])
            patient.phone = str(data["phone"])
            patient.email = str(data["email"]) if data.get("email") else None
            patient.address = str(data["address"])
            add_outbox(
                session,
                OutboxRow,
                "patient.updated",
                "patients-service",
                self._event_payload(patient, actor_id),
            )
            view = self.view(patient)
            session.commit()
            return view

    def set_status(
        self,
        patient_id: UUID,
        status: str,
        actor_id: UUID | None = None,
    ) -> dict[str, object]:
        with self.factory() as session:
            patient = self._find(session, patient_id)
            patient.status = status
            session.add(
                StatusHistoryRow(patient_id=patient.id, status=status, at=datetime.now(UTC))
            )
            add_outbox(
                session,
                OutboxRow,
                "patient.updated",
                "patients-service",
                self._event_payload(patient, actor_id),
            )
            view = self.view(patient)
            session.commit()
            return view

    def view(self, patient: PatientRow) -> dict[str, object]:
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

    def _find(self, session: Session, patient_id: UUID) -> PatientRow:
        patient = session.get(PatientRow, patient_id)
        if patient is None:
            raise Problem(404, "No encontrado", "El paciente no existe.")
        return patient

    def _event_payload(self, patient: PatientRow, actor_id: UUID | None) -> dict[str, object]:
        recipients = [str(actor_id)] if actor_id else []
        return {
            "patient_id": str(patient.id),
            "code": patient.code,
            "full_name": f"{patient.given_name} {patient.family_name}",
            "status": patient.status,
            "recipient_ids": recipients,
        }
