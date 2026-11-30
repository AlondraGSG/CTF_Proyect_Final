"""Ajustes de Auth. Los valores por defecto coinciden con .env.example."""

import os
from dataclasses import dataclass
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey

from medicore_common.tokens import generate_keypair, load_private, load_public


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass
class Settings:
    access_minutes: int = 15
    refresh_days: int = 7
    internal_token: str = "local-internal-token"
    admin_email: str = "admin@medicore.example"
    admin_password: str = "Medicore-Admin-Demo-2026"
    doctor_email: str = "elena.rios@medicore.example"
    doctor_password: str = "Medicore-Doctor-Demo-2026"
    receptionist_email: str = "recepcion@medicore.example"
    receptionist_password: str = "Medicore-Reception-Demo-2026"
    private_key: RSAPrivateKey | None = None
    public_key: RSAPublicKey | None = None
    database_url: str = ""
    rabbitmq_url: str = ""

    @classmethod
    def from_env(cls) -> Settings:
        settings = cls(
            access_minutes=int(_env("JWT_ACCESS_MINUTES", "15")),
            refresh_days=int(_env("JWT_REFRESH_DAYS", "7")),
            internal_token=_env("INTERNAL_SERVICE_TOKEN", "local-internal-token"),
            admin_email=_env("DEMO_ADMIN_EMAIL", "admin@medicore.example"),
            admin_password=_env("DEMO_ADMIN_PASSWORD", "Medicore-Admin-Demo-2026"),
            doctor_email=_env("DEMO_DOCTOR_EMAIL", "elena.rios@medicore.example"),
            doctor_password=_env("DEMO_DOCTOR_PASSWORD", "Medicore-Doctor-Demo-2026"),
            receptionist_email=_env("DEMO_RECEPTIONIST_EMAIL", "recepcion@medicore.example"),
            receptionist_password=_env(
                "DEMO_RECEPTIONIST_PASSWORD",
                "Medicore-Reception-Demo-2026",
            ),
            database_url=_env("AUTH_DATABASE_URL", ""),
            rabbitmq_url=_env("RABBITMQ_URL", ""),
        )
        private_path = _env("JWT_PRIVATE_KEY_PATH", "")
        public_path = _env("JWT_PUBLIC_KEY_PATH", "")
        if private_path:
            settings.private_key = load_private(Path(private_path).read_text(encoding="utf-8"))
            settings.public_key = settings.private_key.public_key()
        elif public_path:
            settings.public_key = load_public(Path(public_path).read_text(encoding="utf-8"))
        else:
            settings.private_key, settings.public_key = generate_keypair()
        return settings
