"""Avisos en PostgreSQL."""

from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.domain import _page, notice_text
from app.models import NoticeRow, ProcessedEventRow
from medicore_common.outbox import remember
from medicore_common.problems import Problem


class SqlNoticeStore:
    def __init__(self, factory: sessionmaker[Session]) -> None:
        self.factory = factory

    def create(
        self,
        recipient_user_id: UUID,
        event_id: UUID,
        event_type: str,
        title: str,
        body: str,
    ) -> tuple[dict[str, object], int]:
        with self.factory() as session:
            current = session.scalar(
                select(NoticeRow).where(
                    NoticeRow.event_id == event_id,
                    NoticeRow.recipient_user_id == recipient_user_id,
                )
            )
            if current is not None:
                if current.event_type != event_type:
                    raise Problem(409, "Conflicto", "Ese event_id ya fue registrado.")
                return self.view(current), 200
            notice = NoticeRow(
                id=uuid4(),
                recipient_user_id=recipient_user_id,
                event_id=event_id,
                event_type=event_type,
                title=title,
                body=body,
                created_at=datetime.now(UTC),
            )
            session.add(notice)
            try:
                view = self.view(notice)
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise Problem(409, "Conflicto", "Ese event_id ya fue registrado.") from exc
            return view, 201

    def list_for(
        self,
        user_id: UUID,
        unread: bool | None,
        page: int,
        page_size: int,
    ) -> dict[str, object]:
        with self.factory() as session:
            statement = select(NoticeRow).where(NoticeRow.recipient_user_id == user_id)
            if unread:
                statement = statement.where(NoticeRow.read_at.is_(None))
            rows = session.scalars(statement.order_by(NoticeRow.created_at.desc())).all()
            return _page([self.view(item) for item in rows], page, page_size)

    def get(self, notice_id: UUID, user_id: UUID) -> dict[str, object]:
        with self.factory() as session:
            return self.view(self._own(session, notice_id, user_id))

    def mark_read(self, notice_id: UUID, user_id: UUID) -> dict[str, object]:
        with self.factory() as session:
            notice = self._own(session, notice_id, user_id)
            if notice.read_at is None:
                notice.read_at = datetime.now(UTC)
            view = self.view(notice)
            session.commit()
            return view

    def apply_event(self, message: dict[str, object]) -> None:
        payload = message.get("payload")
        if not isinstance(payload, dict):
            return
        event_id = UUID(str(message["event_id"]))
        event_type = str(message["event_type"])
        with self.factory() as session:
            if session.get(ProcessedEventRow, event_id) is not None:
                return
        title, text = notice_text(event_type, payload)
        recipients = payload.get("recipient_ids")
        if isinstance(recipients, list):
            for recipient in recipients:
                self.create(UUID(str(recipient)), event_id, event_type, title, text)
        with self.factory() as session:
            remember(session, ProcessedEventRow, event_id, event_type)
            session.commit()

    def view(self, notice: NoticeRow) -> dict[str, object]:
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

    def _own(self, session: Session, notice_id: UUID, user_id: UUID) -> NoticeRow:
        notice = session.get(NoticeRow, notice_id)
        if notice is None or notice.recipient_user_id != user_id:
            raise Problem(404, "No encontrado", "El aviso no existe.")
        return notice
