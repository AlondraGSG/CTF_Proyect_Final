"""Agenda de demostración. El solapamiento se garantiza en memoria hasta PostgreSQL."""

import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4
from zoneinfo import ZoneInfo

from app.directory import RemoteDirectory
from medicore_common.problems import Problem

TRANSITIONS = {
    "PENDING": {"CONFIRMED"},
    "CONFIRMED": {"COMPLETED"},
}


@dataclass
class Appointment:
    id: UUID
    patient_id: UUID
    patient_code: str
    patient_name: str
    doctor_id: UUID
    doctor_name: str
    starts_at: datetime
    ends_at: datetime
    status: str
    reason: str
    version: int
    created_at: datetime


@dataclass
class AppointmentStore:
    directory: RemoteDirectory
    timezone: str
    items: dict[UUID, Appointment] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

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
        with self._lock:
            self._ensure_free(doctor.id, start, end, ignore=None)
            item = Appointment(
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
            self.items[item.id] = item
            return self.view(item)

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
        with self._lock:
            rows = self._visible(actor_id, actor_role)
            if doctor_id:
                if actor_role == "DOCTOR" and doctor_id != actor_id:
                    raise Problem(403, "Prohibido", "El médico solo consulta su agenda.")
                rows = [item for item in rows if item.doctor_id == doctor_id]
            if patient_id:
                rows = [item for item in rows if item.patient_id == patient_id]
            if status:
                rows = [item for item in rows if item.status == status]
            rows.sort(key=lambda item: item.starts_at)
            return _page([self.view(item) for item in rows], page, page_size)

    def get(self, appointment_id: UUID, actor_id: UUID, actor_role: str) -> dict[str, object]:
        with self._lock:
            item = self._visible_one(appointment_id, actor_id, actor_role)
            return self.view(item)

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
        with self._lock:
            item = self._editable(appointment_id, actor_id, actor_role, version)
            self._ensure_free(item.doctor_id, start, end, ignore=item.id)
            item.starts_at = start
            item.ends_at = end
            item.reason = reason
            item.version += 1
            return self.view(item)

    def cancel(
        self,
        appointment_id: UUID,
        reason: str,
        version: int,
        actor_id: UUID,
        actor_role: str,
    ) -> dict[str, object]:
        with self._lock:
            item = self._editable(appointment_id, actor_id, actor_role, version)
            item.status = "CANCELLED"
            item.reason = reason
            item.version += 1
            return self.view(item)

    def set_status(
        self,
        appointment_id: UUID,
        status: str,
        version: int,
        actor_id: UUID,
        actor_role: str,
    ) -> dict[str, object]:
        with self._lock:
            item = self._editable(appointment_id, actor_id, actor_role, version)
            allowed = TRANSITIONS.get(item.status, set())
            if status not in allowed:
                raise Problem(409, "Conflicto", "Esa transición de estado no está permitida.")
            item.status = status
            item.version += 1
            return self.view(item)

    def availability(self, doctor_id: UUID, day: datetime) -> dict[str, object]:
        zone = ZoneInfo(self.timezone)
        local_day = day.astimezone(zone) if day.tzinfo else day.replace(tzinfo=zone)
        if local_day.weekday() >= 5:
            return {"doctor_id": str(doctor_id), "date": local_day.date().isoformat(), "slots": []}
        opening = local_day.replace(hour=8, minute=0, second=0, microsecond=0)
        slots: list[str] = []
        with self._lock:
            taken = [
                item
                for item in self.items.values()
                if item.doctor_id == doctor_id and item.status != "CANCELLED"
            ]
            cursor = opening
            for _ in range(20):
                end = cursor + timedelta(minutes=30)
                start_utc = cursor.astimezone(UTC)
                end_utc = end.astimezone(UTC)
                if not any(
                    _overlaps(item.starts_at, item.ends_at, start_utc, end_utc) for item in taken
                ):
                    slots.append(cursor.isoformat())
                cursor = end
        return {
            "doctor_id": str(doctor_id),
            "date": opening.date().isoformat(),
            "slots": slots,
        }

    def stats(self, actor_id: UUID, actor_role: str, doctor_id: UUID | None) -> dict[str, object]:
        with self._lock:
            rows = self._visible(actor_id, actor_role)
            if doctor_id:
                if actor_role == "DOCTOR" and doctor_id != actor_id:
                    raise Problem(403, "Prohibido", "El médico solo consulta su agenda.")
                rows = [item for item in rows if item.doctor_id == doctor_id]
            counts = {name: 0 for name in ("PENDING", "CONFIRMED", "COMPLETED", "CANCELLED")}
            for item in rows:
                counts[item.status] += 1
            return {"total": len(rows), "by_status": counts}

    def view(self, item: Appointment) -> dict[str, object]:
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

    def _visible(self, actor_id: UUID, actor_role: str) -> list[Appointment]:
        rows = list(self.items.values())
        if actor_role == "DOCTOR":
            return [item for item in rows if item.doctor_id == actor_id]
        return rows

    def _visible_one(self, appointment_id: UUID, actor_id: UUID, actor_role: str) -> Appointment:
        item = self.items.get(appointment_id)
        if item is None or (actor_role == "DOCTOR" and item.doctor_id != actor_id):
            raise Problem(404, "No encontrado", "La cita no existe.")
        return item

    def _editable(
        self,
        appointment_id: UUID,
        actor_id: UUID,
        actor_role: str,
        version: int,
    ) -> Appointment:
        item = self._visible_one(appointment_id, actor_id, actor_role)
        if item.status in {"COMPLETED", "CANCELLED"}:
            raise Problem(409, "Conflicto", "La cita ya no se puede modificar.")
        if item.version != version:
            raise Problem(409, "Conflicto", "La cita fue modificada. Vuelve a leerla.")
        return item

    def _ensure_free(
        self,
        doctor_id: UUID,
        start: datetime,
        end: datetime,
        ignore: UUID | None,
    ) -> None:
        for item in self.items.values():
            if item.id == ignore or item.doctor_id != doctor_id or item.status == "CANCELLED":
                continue
            if _overlaps(item.starts_at, item.ends_at, start, end):
                raise Problem(409, "Conflicto", "El médico ya tiene una cita en ese horario.")


def clinic_slot(starts_at: datetime, tz_name: str) -> tuple[datetime, datetime]:
    if starts_at.tzinfo is None or starts_at.utcoffset() is None:
        raise Problem(422, "Horario inválido", "La hora debe incluir zona horaria.")
    zone = ZoneInfo(tz_name)
    local = starts_at.astimezone(zone)
    if local.second or local.microsecond or local.minute not in {0, 30}:
        raise Problem(422, "Horario inválido", "La cita debe empezar en un bloque de 30 minutos.")
    if local.weekday() >= 5:
        raise Problem(422, "Horario inválido", "La agenda abre de lunes a viernes.")
    end_local = local + timedelta(minutes=30)
    opening = local.replace(hour=8, minute=0, second=0, microsecond=0)
    closing = local.replace(hour=18, minute=0, second=0, microsecond=0)
    if local < opening or end_local > closing:
        raise Problem(422, "Horario inválido", "La agenda atiende de 08:00 a 18:00.")
    return local.astimezone(UTC), end_local.astimezone(UTC)


def _overlaps(start_a: datetime, end_a: datetime, start_b: datetime, end_b: datetime) -> bool:
    return start_a < end_b and start_b < end_a


def _page(items: list[dict[str, object]], page: int, page_size: int) -> dict[str, object]:
    start = (page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "page": page,
        "page_size": page_size,
        "total": len(items),
    }
