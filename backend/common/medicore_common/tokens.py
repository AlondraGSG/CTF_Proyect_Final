"""Access token RS256. La clave privada no sale de Auth."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import jwt
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey, RSAPublicKey

ISSUER = "medicore-auth"
AUDIENCE = "medicore"
ALGORITHM = "RS256"


@dataclass(frozen=True)
class AccessClaims:
    sub: str
    role: str
    jti: str


def generate_keypair() -> tuple[RSAPrivateKey, RSAPublicKey]:
    private_key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    return private_key, private_key.public_key()


def public_pem(key: RSAPublicKey) -> str:
    return key.public_bytes(
        serialization.Encoding.PEM,
        serialization.PublicFormat.SubjectPublicKeyInfo,
    ).decode()


def private_pem(key: RSAPrivateKey) -> str:
    return key.private_bytes(
        serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,
        serialization.NoEncryption(),
    ).decode()


def load_private(pem: str) -> RSAPrivateKey:
    key = serialization.load_pem_private_key(pem.encode(), password=None)
    if not isinstance(key, RSAPrivateKey):
        raise TypeError("La clave privada debe ser RSA.")
    return key


def load_public(pem: str) -> RSAPublicKey:
    key = serialization.load_pem_public_key(pem.encode())
    if not isinstance(key, RSAPublicKey):
        raise TypeError("La clave pública debe ser RSA.")
    return key


def issue_access(private_key: RSAPrivateKey, subject: str, role: str, minutes: int = 15) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": subject,
        "role": role,
        "iat": now,
        "exp": now + timedelta(minutes=minutes),
        "jti": str(uuid4()),
        "iss": ISSUER,
        "aud": AUDIENCE,
    }
    token = jwt.encode(payload, private_key, algorithm=ALGORITHM)
    if isinstance(token, bytes):
        return token.decode()
    return token


def decode_access(token: str, public_key: RSAPublicKey) -> AccessClaims:
    data = jwt.decode(
        token,
        public_key,
        algorithms=[ALGORITHM],
        audience=AUDIENCE,
        issuer=ISSUER,
        leeway=10,
    )
    role = data.get("role")
    if role not in {"ADMIN", "DOCTOR", "RECEPTIONIST"}:
        raise jwt.InvalidTokenError("rol no reconocido")
    return AccessClaims(sub=str(data["sub"]), role=str(role), jti=str(data["jti"]))
