"""Contratos de Appointments."""

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field


class AppointmentIn(BaseModel):
    patient_id: UUID
    doctor_id: UUID
    starts_at: datetime
    reason: str = Field(min_length=3, max_length=200)


class AppointmentUpdate(BaseModel):
    starts_at: datetime
    reason: str = Field(min_length=3, max_length=200)
    version: int = Field(ge=1)


class CancelIn(BaseModel):
    reason: str = Field(min_length=3, max_length=200)
    version: int = Field(ge=1)


class StatusIn(BaseModel):
    status: Literal["CONFIRMED", "COMPLETED"]
    version: int = Field(ge=1)
