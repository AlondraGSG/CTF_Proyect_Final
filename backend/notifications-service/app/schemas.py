"""Contratos de Notifications."""

from uuid import UUID

from pydantic import BaseModel, Field


class NoticeIn(BaseModel):
    recipient_user_id: UUID
    event_id: UUID
    event_type: str = Field(min_length=3, max_length=80)
    title: str = Field(min_length=3, max_length=120)
    body: str = Field(min_length=3, max_length=500)
