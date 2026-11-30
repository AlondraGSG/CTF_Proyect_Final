"""Avisos del tablero. El consumidor de RabbitMQ usará el alta interna en la fase 4."""

import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID, uuid4

from medicore_common.problems import Problem

CLINICAL_KEYS = {
    "note",
    "notes",
    "symptom",
    "symptoms",
    "diagnosis",
    "diagnoses",
}


@dataclass
class Notice:
    id: UUID
    recipient_user_id: UUID
    event_id: UUID
    event_type: str
    title: str
    body: str
    created_at: datetime
    read_at: datetime | None = None


@dataclass
class NoticeStore:
    items: dict[UUID, Notice] = field(default_factory=dict)
    by_event: dict[tuple[UUID, UUID], UUID] = field(default_factory=dict)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def create(
        self,
        recipient_user_id: UUID,
        event_id: UUID,
        event_type: str,
        title: str,
        body: str,
    ) -> tuple[dict[str, object], int]:
        with self._lock:
            key = (event_id, recipient_user_id)
            existing_id = self.by_event.get(key)
            if existing_id is not None:
                current = self.items[existing_id]
                if current.event_type != event_type:
                    raise Problem(409, "Conflicto", "Ese event_id ya fue registrado.")
                return self.view(current), 200
            notice = Notice(
                id=uuid4(),
                recipient_user_id=recipient_user_id,
                event_id=event_id,
                event_type=event_type,
                title=title,
                body=body,
                created_at=datetime.now(UTC),
            )
            self.items[notice.id] = notice
            self.by_event[key] = notice.id
            return self.view(notice), 201

    def list_for(
        self,
        user_id: UUID,
        unread: bool | None,
        page: int,
        page_size: int,
    ) -> dict[str, object]:
        with self._lock:
            rows = [item for item in self.items.values() if item.recipient_user_id == user_id]
            if unread:
                rows = [item for item in rows if item.read_at is None]
            rows.sort(key=lambda item: item.created_at, reverse=True)
            return _page([self.view(item) for item in rows], page, page_size)

    def get(self, notice_id: UUID, user_id: UUID) -> dict[str, object]:
        with self._lock:
            notice = self._own(notice_id, user_id)
            return self.view(notice)

    def mark_read(self, notice_id: UUID, user_id: UUID) -> dict[str, object]:
        with self._lock:
            notice = self._own(notice_id, user_id)
            if notice.read_at is None:
                notice.read_at = datetime.now(UTC)
            return self.view(notice)

    def view(self, notice: Notice) -> dict[str, object]:
        return {
            "id": str(notice.id),
            "recipient_user_id": str(notice.recipient_user_id),
            "event_id": str(notice.event_id),
            "event_type": notice.event_type,
            "title": notice.title,
            "body": notice.body,
            "created_at": notice.created_at.isoformat(),
            "read_at": notice.read_at.isoformat() if notice.read_at else None,
        }

    def _own(self, notice_id: UUID, user_id: UUID) -> Notice:
        notice = self.items.get(notice_id)
        if notice is None or notice.recipient_user_id != user_id:
            raise Problem(404, "No encontrado", "El aviso no existe.")
        return notice


def notice_text(event_type: str, payload: dict[str, object]) -> tuple[str, str]:
    if event_type.startswith("patient."):
        code = payload.get("code", "")
        status = payload.get("status", "")
        return "Paciente", f"El paciente {code} quedó en estado {status}."
    if event_type.startswith("appointment."):
        status = payload.get("status", "")
        return "Cita", f"La cita quedó en estado {status}."
    if event_type == "medical_record.created":
        return "Expediente", "Se abrió un expediente."
    return "Aviso", "Hay una novedad administrativa."


def reject_clinical_keys(payload: dict[str, object]) -> None:
    found = CLINICAL_KEYS.intersection(str(key).lower() for key in payload)
    if found:
        raise Problem(422, "Solicitud inválida", "Un aviso no puede incluir texto clínico.")


def _page(items: list[dict[str, object]], page: int, page_size: int) -> dict[str, object]:
    start = (page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "page": page,
        "page_size": page_size,
        "total": len(items),
    }
