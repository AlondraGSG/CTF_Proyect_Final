"""Fila outbox y marca de eventos ya aplicados."""

import json
from datetime import UTC, datetime
from uuid import UUID, uuid4

from sqlalchemy import select

from medicore_common.broker import publish
from medicore_common.events import envelope


def add_outbox(session, model, event_type: str, producer: str, payload: dict[str, object]) -> None:
    message = envelope(event_type, producer, payload)
    session.add(
        model(
            id=uuid4(),
            event_id=UUID(str(message["event_id"])),
            event_type=event_type,
            body=json.dumps(message),
            created_at=datetime.now(UTC),
            published_at=None,
        )
    )


def relay(session, url: str, model) -> int:
    rows = session.scalars(select(model).where(model.published_at.is_(None)).limit(20)).all()
    sent = 0
    for row in rows:
        publish(url, row.event_type, row.body)
        row.published_at = datetime.now(UTC)
        session.commit()
        sent += 1
    return sent


def remember(session, model, event_id: UUID, event_type: str) -> bool:
    """Devuelve False si el evento ya se aplicó."""

    if session.get(model, event_id) is not None:
        return False
    session.add(model(event_id=event_id, event_type=event_type, processed_at=datetime.now(UTC)))
    return True
