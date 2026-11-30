"""Contratos de Patients."""

from datetime import date
from typing import Literal

from pydantic import BaseModel, Field, field_validator

from app.domain import clinic_today


class PatientIn(BaseModel):
    given_name: str = Field(min_length=2, max_length=80)
    family_name: str = Field(min_length=2, max_length=80)
    birth_date: date
    sex: Literal["FEMALE", "MALE", "UNSPECIFIED"]
    phone: str = Field(min_length=10, max_length=15)
    email: str | None = Field(default=None, max_length=160)
    address: str = Field(min_length=5, max_length=200)

    @field_validator("phone")
    @classmethod
    def phone_digits(cls, value: str) -> str:
        digits = "".join(char for char in value if char.isdigit())
        if len(digits) < 10 or len(digits) > 15:
            raise ValueError("El teléfono debe tener entre 10 y 15 dígitos.")
        return digits

    @field_validator("birth_date")
    @classmethod
    def birth_in_range(cls, value: date) -> date:
        if value > clinic_today() or value.year < 1900:
            raise ValueError("La fecha de nacimiento no es válida.")
        return value

    @field_validator("email")
    @classmethod
    def email_shape(cls, value: str | None) -> str | None:
        if value is None or value == "":
            return None
        text = value.strip().lower()
        if "@" not in text or text.startswith("@") or text.endswith("@"):
            raise ValueError("El correo no es válido.")
        return text


class StatusIn(BaseModel):
    status: Literal["ACTIVE", "INACTIVE"]
