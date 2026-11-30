"""Identidades, Argon2 y refresh opaco. La persistencia llega en la fase 4."""

import hashlib
import os
import secrets
import threading
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPrivateKey

from app.settings import Settings
from medicore_common.problems import Problem
from medicore_common.tokens import issue_access

ROLES = {"ADMIN", "DOCTOR", "RECEPTIONIST"}


def build_hasher() -> PasswordHasher:
    if os.environ.get("MEDICORE_ARGON_TEST") == "1":
        return PasswordHasher(time_cost=1, memory_cost=8, parallelism=1)
    return PasswordHasher()


@dataclass
class User:
    id: UUID
    email: str
    full_name: str
    password_hash: str
    role: str
    status: str
    specialty: str | None
    license_number: str | None
    created_at: datetime


@dataclass
class Refresh:
    token_hash: str
    user_id: UUID
    family_id: UUID
    expires_at: datetime
    revoked: bool = False


@dataclass
class Audit:
    actor_id: str
    action: str
    resource: str
    at: datetime


@dataclass
class AuthStore:
    settings: Settings
    hasher: PasswordHasher = field(default_factory=build_hasher)
    users: dict[UUID, User] = field(default_factory=dict)
    by_email: dict[str, UUID] = field(default_factory=dict)
    refreshes: dict[str, Refresh] = field(default_factory=dict)
    audit: list[Audit] = field(default_factory=list)
    _lock: threading.Lock = field(default_factory=threading.Lock)

    def reset(self) -> None:
        with self._lock:
            self.users.clear()
            self.by_email.clear()
            self.refreshes.clear()
            self.audit.clear()
            self._seed()

    def _seed(self) -> None:
        self._insert(
            email=self.settings.admin_email,
            password=self.settings.admin_password,
            full_name="Administrador de demostración",
            role="ADMIN",
            specialty=None,
            license_number=None,
        )
        self._insert(
            email=self.settings.doctor_email,
            password=self.settings.doctor_password,
            full_name="Elena Ríos",
            role="DOCTOR",
            specialty="Medicina familiar",
            license_number="MED-DEMO-0001",
        )
        self._insert(
            email=self.settings.receptionist_email,
            password=self.settings.receptionist_password,
            full_name="Recepción de demostración",
            role="RECEPTIONIST",
            specialty=None,
            license_number=None,
        )

    def _insert(
        self,
        email: str,
        password: str,
        full_name: str,
        role: str,
        specialty: str | None,
        license_number: str | None,
        status: str = "ACTIVE",
    ) -> User:
        user = User(
            id=uuid4(),
            email=email.lower(),
            full_name=full_name,
            password_hash=self.hasher.hash(password),
            role=role,
            status=status,
            specialty=specialty,
            license_number=license_number,
            created_at=datetime.now(UTC),
        )
        self.users[user.id] = user
        self.by_email[user.email] = user.id
        return user

    def _record(self, actor_id: str, action: str, resource: str) -> None:
        self.audit.append(
            Audit(actor_id=actor_id, action=action, resource=resource, at=datetime.now(UTC))
        )

    def _private_key(self) -> RSAPrivateKey:
        if self.settings.private_key is None:
            raise Problem(503, "No listo", "Auth no tiene clave privada.")
        return self.settings.private_key

    def public_view(self, user: User) -> dict[str, object]:
        return {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "role": user.role,
            "status": user.status,
            "specialty": user.specialty,
            "license_number": user.license_number,
            "created_at": user.created_at.isoformat(),
        }

    def internal_view(self, user: User) -> dict[str, object]:
        return {
            "id": str(user.id),
            "full_name": user.full_name,
            "role": user.role,
            "status": user.status,
            "specialty": user.specialty if user.role == "DOCTOR" else None,
        }

    def login(self, email: str, password: str) -> dict[str, object]:
        with self._lock:
            user_id = self.by_email.get(email.lower())
            user = self.users.get(user_id) if user_id else None
            if user is None or not self._password_ok(user, password):
                self._record("anonymous", "login_failed", email.lower())
                raise Problem(401, "No autenticado", "Correo o contraseña incorrectos.")
            if user.status != "ACTIVE":
                self._record(str(user.id), "login_inactive", str(user.id))
                raise Problem(403, "Prohibido", "La cuenta está inactiva.")
            self._record(str(user.id), "login", str(user.id))
            return self._issue_pair(user, family_id=uuid4())

    def refresh(self, raw_token: str) -> dict[str, object]:
        with self._lock:
            current = self.refreshes.get(_hash(raw_token))
            if current is None:
                raise Problem(401, "No autenticado", "El refresh no es válido.")
            if current.revoked:
                self._revoke_family(current.family_id)
                self._record(str(current.user_id), "refresh_reuse", str(current.family_id))
                raise Problem(
                    401,
                    "No autenticado",
                    "El refresh ya fue usado y la sesión se cerró.",
                )
            if current.expires_at <= datetime.now(UTC):
                current.revoked = True
                raise Problem(401, "No autenticado", "El refresh está vencido.")
            user = self.users[current.user_id]
            if user.status != "ACTIVE":
                current.revoked = True
                raise Problem(403, "Prohibido", "La cuenta está inactiva.")
            current.revoked = True
            self._record(str(user.id), "refresh", str(user.id))
            return self._issue_pair(user, family_id=current.family_id)

    def logout(self, actor_id: UUID, raw_token: str | None) -> None:
        with self._lock:
            if raw_token:
                current = self.refreshes.get(_hash(raw_token))
                if current is not None and current.user_id == actor_id:
                    current.revoked = True
            self._record(str(actor_id), "logout", str(actor_id))

    def register(
        self,
        actor_id: UUID,
        email: str,
        password: str,
        full_name: str,
        role: str,
        specialty: str | None,
        license_number: str | None,
    ) -> dict[str, object]:
        with self._lock:
            normalized = email.lower()
            if normalized in self.by_email:
                raise Problem(409, "Conflicto", "Ese correo ya está registrado.")
            if role == "DOCTOR" and (not specialty or not license_number):
                raise Problem(
                    422,
                    "Solicitud inválida",
                    "Un médico necesita especialidad y cédula ficticia.",
                )
            user = self._insert(
                email=normalized,
                password=password,
                full_name=full_name,
                role=role,
                specialty=specialty if role == "DOCTOR" else None,
                license_number=license_number if role == "DOCTOR" else None,
            )
            self._record(str(actor_id), "register", str(user.id))
            return self.public_view(user)

    def signup(
        self,
        email: str,
        password: str,
        full_name: str,
        role: str,
        specialty: str | None,
        license_number: str | None,
    ) -> dict[str, object]:
        if role not in {"DOCTOR", "RECEPTIONIST"}:
            raise Problem(403, "Prohibido", "El alta pública no crea administradores.")
        with self._lock:
            normalized = email.lower()
            if normalized in self.by_email:
                raise Problem(409, "Conflicto", "Ese correo ya está registrado.")
            if role == "DOCTOR" and (not specialty or not license_number):
                raise Problem(
                    422,
                    "Solicitud inválida",
                    "Un médico necesita especialidad y cédula ficticia.",
                )
            user = self._insert(
                email=normalized,
                password=password,
                full_name=full_name,
                role=role,
                specialty=specialty if role == "DOCTOR" else None,
                license_number=license_number if role == "DOCTOR" else None,
            )
            self._record(str(user.id), "self_register", str(user.id))
            return self.public_view(user)

    def change_password(self, user_id: UUID, current: str, new: str) -> None:
        with self._lock:
            user = self._active(user_id)
            if not self._password_ok(user, current):
                raise Problem(401, "No autenticado", "La contraseña actual no coincide.")
            if current == new:
                raise Problem(422, "Solicitud inválida", "La contraseña nueva debe ser distinta.")
            user.password_hash = self.hasher.hash(new)
            self._revoke_user(user.id)
            self._record(str(user.id), "password_change", str(user.id))

    def list_users(
        self,
        page: int,
        page_size: int,
        role: str | None,
        status: str | None,
    ) -> dict[str, object]:
        with self._lock:
            rows = list(self.users.values())
            if role:
                rows = [user for user in rows if user.role == role]
            if status:
                rows = [user for user in rows if user.status == status]
            rows.sort(key=lambda user: user.email)
            return _page([self.public_view(user) for user in rows], page, page_size)

    def get_user(self, user_id: UUID) -> dict[str, object]:
        with self._lock:
            user = self.users.get(user_id)
            if user is None:
                raise Problem(404, "No encontrado", "El usuario no existe.")
            return self.public_view(user)

    def get_internal(self, user_id: UUID) -> dict[str, object]:
        with self._lock:
            user = self.users.get(user_id)
            if user is None:
                raise Problem(404, "No encontrado", "El usuario no existe.")
            return self.internal_view(user)

    def update_account(
        self,
        actor: User,
        user_id: UUID,
        full_name: str | None,
        status: str | None,
        specialty: str | None,
        license_number: str | None,
    ) -> dict[str, object]:
        with self._lock:
            target = self.users.get(user_id)
            if target is None:
                raise Problem(404, "No encontrado", "El usuario no existe.")
            if actor.role == "ADMIN":
                if specialty is not None or license_number is not None:
                    raise Problem(
                        403,
                        "Prohibido",
                        "El perfil profesional lo actualiza el médico.",
                    )
                if full_name is None and status is None:
                    raise Problem(422, "Solicitud inválida", "No hay cambios de cuenta.")
                if full_name is not None:
                    target.full_name = full_name
                if status is not None:
                    target.status = status
            elif actor.role == "DOCTOR" and actor.id == target.id:
                if full_name is not None or status is not None:
                    raise Problem(403, "Prohibido", "El médico no cambia datos de cuenta.")
                if target.role != "DOCTOR":
                    raise Problem(403, "Prohibido", "La cuenta no tiene perfil profesional.")
                if specialty is None and license_number is None:
                    raise Problem(422, "Solicitud inválida", "No hay cambios de perfil.")
                if specialty is not None:
                    target.specialty = specialty
                if license_number is not None:
                    target.license_number = license_number
            else:
                raise Problem(403, "Prohibido", "No puedes modificar esta cuenta.")
            self._record(str(actor.id), "user_update", str(target.id))
            return self.public_view(target)

    def change_role(
        self,
        actor_id: UUID,
        user_id: UUID,
        role: str,
        specialty: str | None,
        license_number: str | None,
    ) -> dict[str, object]:
        with self._lock:
            if actor_id == user_id:
                raise Problem(403, "Prohibido", "Un usuario no puede cambiar su propio rol.")
            target = self.users.get(user_id)
            if target is None:
                raise Problem(404, "No encontrado", "El usuario no existe.")
            if role not in ROLES:
                raise Problem(422, "Solicitud inválida", "El rol no es válido.")
            if role == "DOCTOR" and not (
                (specialty or target.specialty) and (license_number or target.license_number)
            ):
                raise Problem(
                    422,
                    "Solicitud inválida",
                    "Un médico necesita especialidad y cédula ficticia.",
                )
            target.role = role
            if role == "DOCTOR":
                target.specialty = specialty or target.specialty
                target.license_number = license_number or target.license_number
            self._revoke_user(target.id)
            self._record(str(actor_id), "role_change", str(target.id))
            return self.public_view(target)

    def require_active(self, user_id: UUID, token_role: str) -> User:
        with self._lock:
            user = self.users.get(user_id)
            if user is None or user.status != "ACTIVE":
                raise Problem(401, "No autenticado", "La sesión ya no es válida.")
            if user.role != token_role:
                raise Problem(401, "No autenticado", "La sesión ya no coincide con la cuenta.")
            return user

    def _active(self, user_id: UUID) -> User:
        user = self.users.get(user_id)
        if user is None or user.status != "ACTIVE":
            raise Problem(401, "No autenticado", "La sesión ya no es válida.")
        return user

    def _password_ok(self, user: User, password: str) -> bool:
        try:
            self.hasher.verify(user.password_hash, password)
        except VerifyMismatchError:
            return False
        return True

    def _issue_pair(self, user: User, family_id: UUID) -> dict[str, object]:
        raw = secrets.token_urlsafe(32)
        self.refreshes[_hash(raw)] = Refresh(
            token_hash=_hash(raw),
            user_id=user.id,
            family_id=family_id,
            expires_at=datetime.now(UTC) + timedelta(days=self.settings.refresh_days),
        )
        access = issue_access(
            self._private_key(),
            str(user.id),
            user.role,
            self.settings.access_minutes,
        )
        return {
            "access_token": access,
            "refresh_token": raw,
            "token_type": "bearer",
            "expires_in": self.settings.access_minutes * 60,
        }

    def _revoke_family(self, family_id: UUID) -> None:
        for item in self.refreshes.values():
            if item.family_id == family_id:
                item.revoked = True

    def _revoke_user(self, user_id: UUID) -> None:
        for item in self.refreshes.values():
            if item.user_id == user_id:
                item.revoked = True


def _hash(raw: str) -> str:
    return hashlib.sha256(raw.encode()).hexdigest()


def _page(items: list[dict[str, object]], page: int, page_size: int) -> dict[str, object]:
    start = (page - 1) * page_size
    return {
        "items": items[start : start + page_size],
        "page": page,
        "page_size": page_size,
        "total": len(items),
    }
