"""Sobre de eventos. La carga útil no lleva texto clínico."""

from datetime import UTC, datetime
from uuid import uuid4


def envelope(event_type: str, producer: str, payload: dict[str, object]) -> dict[str, object]:
    return {
        "event_id": str(uuid4()),
        "event_type": event_type,
        "occurred_at": datetime.now(UTC).isoformat(),
        "producer": producer,
        "payload": payload,
    }
