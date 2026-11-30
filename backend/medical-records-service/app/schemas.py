"""Contratos de Medical Records."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


def _lines(values: list[str]) -> list[str]:
    cleaned = [" ".join(value.split()) for value in values]
    if any(not value or len(value) > 200 for value in cleaned):
        raise ValueError("Cada síntoma o diagnóstico debe tener entre 1 y 200 caracteres.")
    return cleaned


class RecordIn(BaseModel):
    patient_id: UUID


class EntryIn(BaseModel):
    note: str = Field(min_length=1, max_length=4000)
    symptoms: list[str] = Field(default_factory=list, max_length=20)
    diagnoses: list[str] = Field(default_factory=list, max_length=20)

    @field_validator("note")
    @classmethod
    def note_text(cls, value: str) -> str:
        text = value.strip()
        if not text:
            raise ValueError("La nota no puede estar vacía.")
        return text

    @field_validator("symptoms", "diagnoses")
    @classmethod
    def clinical_lines(cls, values: list[str]) -> list[str]:
        return _lines(values)


class GrantIn(BaseModel):
    doctor_id: UUID
    level: Literal["READ", "WRITE"]


class ProjectionIn(BaseModel):
    patient_id: UUID
    doctor_id: UUID
    appointment_id: UUID
