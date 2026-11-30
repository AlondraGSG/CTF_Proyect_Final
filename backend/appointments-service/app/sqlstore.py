"""Agenda en PostgreSQL. El solapamiento también lo impone btree_gist."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.directory import RemoteDirectory
from app.domain import TRANSITIONS, _overlaps, _page, clinic_slot
from app.models import AppointmentRow, OutboxRow, ProcessedEventRow
from medicore_common.outbox import add_outbox, remember
from medicore_common.problems import Problem


class SqlAppointmentStore:
    def __init__(
        self,
        factory: sessionmaker[Session],
        directory: RemoteDirectory,
        timezone: str,
    ) -> None:
        self.factory = factory
        self.directory = directory
        self.timezone = timezone

    def create(
        self,
        patient_id: UUID,
        doctor_id: UUID,
        starts_at: datetime,
        reason: str,
        actor_id: UUID | None = None,
    ) -> dict[str, object]:
        start, end = clinic_slot(starts_at, self.timezone)
        doctor = self.directory.doctor(doctor_id)
        patient = self.directory.patient(patient_id)
        with self.factory() as session:
            item = AppointmentRow(
                id=uuid4(),
                patient_id=patient.id,
                patient_code=patient.code,
                patient_name=patient.full_name,
                doctor_id=doctor.id,
                doctor_name=doctor.full_name,
                starts_at=start,
                ends_at=end,
                status="PENDING",
                reason=reason,
                version=1,
                created_at=datetime.now(UTC),
            )
            session.add(item)
            self._enqueue(session, item, "appointment.created", actor_id)
            try:
                view = self.view(item)
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise Problem(
                    409, "Conflicto", "El médico ya tiene una cita en ese horario."
                ) from exc
            return view

    def list_items(
        self,
        page: int,
        page_size: int,
        doctor_id: UUID | None,
        patient_id: UUID | None,
        status: str | None,
        actor_id: UUID,
        actor_role: str,
    ) -> dict[str, object]:
        with self.factory() as session:
            rows = self._filtered(session, actor_id, actor_role, doctor_id, patient_id, status)
            rows.sort(key=lambda item: item.starts_at)
            return _page([self.view(item) for item in rows], page, page_size)

    def get(self, appointment_id: UUID, actor_id: UUID, actor_role: str) -> dict[str, object]:
        with self.factory() as session:
            return self.view(self._visible_one(session, appointment_id, actor_id, actor_role))

    def update(
        self,
        appointment_id: UUID,
        starts_at: datetime,
        reason: str,
        version: int,
        actor_id: UUID,
        actor_role: str,
    ) -> dict[str, object]:
        start, end = clinic_slot(starts_at, self.timezone)
        with self.factory() as session:
            item = self._editable(session, appointment_id, actor_id, actor_role, version)
            item.starts_at = start
            item.ends_at = end
            item.reason = reason
            item.version += 1
            self._enqueue(session, item, "appointment.updated", actor_id)
            try:
                view = self.view(item)
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise Problem(
                    409, "Conflicto", "El médico ya tiene una cita en ese horario."
                ) from exc
            return view

    def cancel(
        self,
        appointment_id: UUID,
        reason: str,
        version: int,
        actor_id: UUID,
        actor_role: str,
    ) -> dict[str, object]:
        with self.factory() as session:
            item = self._editable(session, appointment_id, actor_id, actor_role, version)
            item.status = "CANCELLED"
            item.reason = reason
            item.version += 1
            self._enqueue(session, item, "appointment.cancelled", actor_id)
            view = self.view(item)
            session.commit()
            return view

    def set_status(
        self,
        appointment_id: UUID,
        status: str,
        version: int,
        actor_id: UUID,
        actor_role: str,
    ) -> dict[str, object]:
        with self.factory() as session:
            item = self._editable(session, appointment_id, actor_id, actor_role, version)
            allowed = TRANSITIONS.get(item.status, set())
            if status not in allowed:
                raise Problem(409, "Conflicto", "Esa transición de estado no está permitida.")
            item.status = status
            item.version += 1
            event_type = (
                "appointment.confirmed" if status == "CONFIRMED" else "appointment.completed"
            )
            self._enqueue(session, item, event_type, actor_id)
            view = self.view(item)
            session.commit()
            return view

    def availability(self, doctor_id: UUID, day: datetime) -> dict[str, object]:
        zone = ZoneInfo(self.timezone)
        local_day = day.astimezone(zone) if day.tzinfo else day.replace(tzinfo=zone)
        opening = local_day.replace(hour=8, minute=0, second=0, microsecond=0)
        if local_day.weekday() >= 5:
            return {"doctor_id": str(doctor_id), "date": opening.date().isoformat(), "slots": []}
        with self.factory() as session:
            taken = session.scalars(
                select(AppointmentRow).where(
                    AppointmentRow.doctor_id == doctor_id,
                    AppointmentRow.status != "CANCELLED",
                )
            ).all()
            slots: list[str] = []
            cursor = opening
            for _ in range(20):
                end = cursor + timedelta(minutes=30)
                start_utc = cursor.astimezone(UTC)
                end_utc = end.astimezone(UTC)
                free = not any(
                    _overlaps(item.starts_at, item.ends_at, start_utc, end_utc) for item in taken
                )
                if free:
                    slots.append(cursor.isoformat())
                cursor = end
        return {"doctor_id": str(doctor_id), "date": opening.date().isoformat(), "slots": slots}

    def stats(self, actor_id: UUID, actor_role: str, doctor_id: UUID | None) -> dict[str, object]:
        with self.factory() as session:
            rows = self._filtered(session, actor_id, actor_role, doctor_id, None, None)
            counts = {name: 0 for name in ("PENDING", "CONFIRMED", "COMPLETED", "CANCELLED")}
            for item in rows:
                counts[item.status] += 1
            return {"total": len(rows), "by_status": counts}

    def apply_patient_event(self, message: dict[str, object]) -> None:
        payload = message.get("payload")
        if not isinstance(payload, dict):
            return
        with self.factory() as session:
            event_id = UUID(str(message["event_id"]))
            if not remember(session, ProcessedEventRow, event_id, str(message["event_type"])):
                session.commit()
                return
            if message["event_type"] == "patient.updated":
                patient_id = UUID(str(payload["patient_id"]))
                rows = session.scalars(
                    select(AppointmentRow).where(AppointmentRow.patient_id == patient_id)
                )
                for item in rows:
                    item.patient_name = str(payload["full_name"])
                    item.patient_code = str(payload["code"])
            session.commit()

    def view(self, item: AppointmentRow) -> dict[str, object]:
        return {
            "id": str(item.id),
            "patient_id": str(item.patient_id),
            "patient_code": item.patient_code,
            "patient_name": item.patient_name,
            "doctor_id": str(item.doctor_id),
            "doctor_name": item.doctor_name,
            "starts_at": item.starts_at.isoformat(),
            "ends_at": item.ends_at.isoformat(),
            "status": item.status,
            "reason": item.reason,
            "version": item.version,
        }

    def _filtered(
        self,
        session: Session,
        actor_id: UUID,
        actor_role: str,
        doctor_id: UUID | None,
        patient_id: UUID | None,
        status: str | None,
    ) -> list[AppointmentRow]:
        if doctor_id and actor_role == "DOCTOR" and doctor_id != actor_id:
            raise Problem(403, "Prohibido", "El médico solo consulta su agenda.")
        statement = select(AppointmentRow)
        if actor_role == "DOCTOR":
            statement = statement.where(AppointmentRow.doctor_id == actor_id)
        elif doctor_id:
            statement = statement.where(AppointmentRow.doctor_id == doctor_id)
        if patient_id:
            statement = statement.where(AppointmentRow.patient_id == patient_id)
        if status:
            statement = statement.where(AppointmentRow.status == status)
        return list(session.scalars(statement))

    def _visible_one(
        self,
        session: Session,
        appointment_id: UUID,
        actor_id: UUID,
        actor_role: str,
    ) -> AppointmentRow:
        item = session.get(AppointmentRow, appointment_id)
        if item is None or (actor_role == "DOCTOR" and item.doctor_id != actor_id):
            raise Problem(404, "No encontrado", "La cita no existe.")
        return item

    def _editable(
        self,
        session: Session,
        appointment_id: UUID,
        actor_id: UUID,
        actor_role: str,
        version: int,
    ) -> AppointmentRow:
        item = self._visible_one(session, appointment_id, actor_id, actor_role)
        if item.status in {"COMPLETED", "CANCELLED"}:
            raise Problem(409, "Conflicto", "La cita ya no se puede modificar.")
        if item.version != version:
            raise Problem(409, "Conflicto", "La cita fue modificada. Vuelve a leerla.")
        return item

    def _enqueue(
        self,
        session: Session,
        item: AppointmentRow,
        event_type: str,
        actor_id: UUID | None,
    ) -> None:
        recipients = [str(item.doctor_id)]
        if actor_id is not None and str(actor_id) not in recipients:
            recipients.append(str(actor_id))
        add_outbox(
            session,
            OutboxRow,
            event_type,
            "appointments-service",
            {
                "appointment_id": str(item.id),
                "patient_id": str(item.patient_id),
                "doctor_id": str(item.doctor_id),
                "starts_at": item.starts_at.isoformat(),
                "ends_at": item.ends_at.isoformat(),
                "status": item.status,
                "recipient_ids": recipients,
            },
        )
