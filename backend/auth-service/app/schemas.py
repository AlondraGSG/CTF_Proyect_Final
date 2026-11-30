"""Contratos de entrada de Auth."""

import re
from typing import Literal

from pydantic import BaseModel, Field, field_validator

OFFICIAL_EMAIL_DOMAINS = frozenset(
    {
        "gmail.com",
        "googlemail.com",
        "outlook.com",
        "outlook.es",
        "outlook.com.mx",
        "hotmail.com",
        "hotmail.es",
        "hotmail.com.mx",
        "live.com",
        "live.com.mx",
        "msn.com",
        "yahoo.com",
        "yahoo.es",
        "yahoo.com.mx",
        "icloud.com",
        "me.com",
        "mac.com",
        "proton.me",
        "protonmail.com",
        "aol.com",
        "gmx.com",
        "gmx.es",
        "zoho.com",
        "mail.com",
    }
)


def official_email(value: str) -> str:
    text = value.strip().lower()
    if text.count("@") != 1:
        raise ValueError("El correo no es válido.")
    local, domain = text.split("@")
    if not local or domain not in OFFICIAL_EMAIL_DOMAINS:
        raise ValueError("Usa un correo de un dominio oficial, como Gmail u Outlook.")
    return text


def account_password(value: str) -> str:
    if len(value) < 8 or len(value) > 128:
        raise ValueError("La contraseña debe tener entre 8 y 32 caracteres.")
    if not re.search(r"[a-z]", value):
        raise ValueError("La contraseña necesita una minúscula.")
    if not re.search(r"[A-Z]", value):
        raise ValueError("La contraseña necesita una mayúscula.")
    if not re.search(r"\d", value):
        raise ValueError("La contraseña necesita un número.")
    if not re.search(r"[^A-Za-z0-9]", value):
        raise ValueError("La contraseña necesita un carácter especial.")
    for previous, current in zip(value, value[1:], strict=False):
        if previous.isdigit() and current.isdigit() and abs(int(previous) - int(current)) == 1:
            raise ValueError("La contraseña no puede tener números continuos, como 12 o 21.")
    return value


def _clean_name(value: str) -> str:
    text = " ".join(value.split())
    if len(text) < 3 or len(text) > 120:
        raise ValueError("El nombre debe tener entre 3 y 120 caracteres.")
    return text


class RefreshIn(BaseModel):
    refresh_token: str = Field(min_length=20, max_length=200)


class LogoutIn(BaseModel):
    refresh_token: str | None = None


class SignupIn(BaseModel):
    email: str = Field(min_length=6, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    full_name: str
    role: Literal["DOCTOR", "RECEPTIONIST"]
    specialty: str | None = Field(default=None, max_length=80)
    license_number: str | None = Field(default=None, max_length=40)

    @field_validator("email")
    @classmethod
    def email_shape(cls, value: str) -> str:
        return official_email(value)

    @field_validator("password")
    @classmethod
    def password_shape(cls, value: str) -> str:
        return account_password(value)

    @field_validator("full_name")
    @classmethod
    def name_shape(cls, value: str) -> str:
        return _clean_name(value)


class RegisterIn(BaseModel):
    email: str = Field(min_length=6, max_length=160)
    password: str = Field(min_length=8, max_length=128)
    full_name: str
    role: Literal["ADMIN", "DOCTOR", "RECEPTIONIST"]
    specialty: str | None = Field(default=None, max_length=80)
    license_number: str | None = Field(default=None, max_length=40)

    @field_validator("email")
    @classmethod
    def email_shape(cls, value: str) -> str:
        return official_email(value)

    @field_validator("password")
    @classmethod
    def password_shape(cls, value: str) -> str:
        return account_password(value)

    @field_validator("full_name")
    @classmethod
    def name_shape(cls, value: str) -> str:
        return _clean_name(value)


class PasswordIn(BaseModel):
    current_password: str = Field(min_length=1, max_length=128)
    new_password: str = Field(min_length=8, max_length=128)

    @field_validator("new_password")
    @classmethod
    def password_shape(cls, value: str) -> str:
        return account_password(value)


class UserPatch(BaseModel):
    full_name: str | None = None
    status: Literal["ACTIVE", "INACTIVE"] | None = None
    specialty: str | None = Field(default=None, max_length=80)
    license_number: str | None = Field(default=None, max_length=40)

    @field_validator("full_name")
    @classmethod
    def name_shape(cls, value: str | None) -> str | None:
        if value is None:
            return None
        return _clean_name(value)


class RolePatch(BaseModel):
    role: Literal["ADMIN", "DOCTOR", "RECEPTIONIST"]
    specialty: str | None = Field(default=None, max_length=80)
    license_number: str | None = Field(default=None, max_length=40)
