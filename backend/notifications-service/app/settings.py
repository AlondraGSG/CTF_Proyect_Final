"""Ajustes de Notifications."""

import os
from dataclasses import dataclass
from pathlib import Path

from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey

from medicore_common.tokens import load_public


def _env(name: str, default: str) -> str:
    return os.environ.get(name, default)


@dataclass
class Settings:
    internal_token: str = "local-internal-token"
    public_key: RSAPublicKey | None = None
    database_url: str = ""
    rabbitmq_url: str = ""

    @classmethod
    def from_env(cls) -> Settings:
        settings = cls(
            internal_token=_env("INTERNAL_SERVICE_TOKEN", "local-internal-token"),
            database_url=_env("NOTIFICATIONS_DATABASE_URL", ""),
            rabbitmq_url=_env("RABBITMQ_URL", ""),
        )
        path = _env("JWT_PUBLIC_KEY_PATH", "")
        if path:
            settings.public_key = load_public(Path(path).read_text(encoding="utf-8"))
        return settings
