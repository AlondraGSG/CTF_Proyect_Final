"""Auth sobre PostgreSQL. La sesión confirma hash, refresh y auditoría juntos."""

import secrets
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

from argon2.exceptions import VerifyMismatchError
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from app.domain import ROLES, User, _hash, _page, build_hasher
from app.models import AuditRow, RefreshRow, UserRow
from app.settings import Settings
from medicore_common.problems import Problem
from medicore_common.tokens import issue_access


class SqlAuthStore:
    def __init__(self, settings: Settings, factory: sessionmaker[Session]) -> None:
        self.settings = settings
        self.factory = factory
        self.hasher = build_hasher()

    def ensure_seed(self) -> None:
        with self.factory() as session:
            exists = session.scalar(select(UserRow.id).limit(1))
            if exists is not None:
                return
            self._insert(
                session,
                self.settings.admin_email,
                self.settings.admin_password,
                "Administrador de demostración",
                "ADMIN",
                None,
                None,
            )
            self._insert(
                session,
                self.settings.doctor_email,
                self.settings.doctor_password,
                "Elena Ríos",
                "DOCTOR",
                "Medicina familiar",
                "MED-DEMO-0001",
            )
            self._insert(
                session,
                self.settings.receptionist_email,
                self.settings.receptionist_password,
                "Recepción de demostración",
                "RECEPTIONIST",
                None,
                None,
            )
            session.commit()

    def login(self, email: str, password: str) -> dict[str, object]:
        with self.factory() as session:
            user = session.scalar(select(UserRow).where(UserRow.email == email.lower()))
            if user is None or not self._password_ok(user.password_hash, password):
                self._audit(session, "anonymous", "login_failed", email.lower())
                session.commit()
                raise Problem(401, "No autenticado", "Correo o contraseña incorrectos.")
            if user.status != "ACTIVE":
                self._audit(session, str(user.id), "login_inactive", str(user.id))
                session.commit()
                raise Problem(403, "Prohibido", "La cuenta está inactiva.")
            self._audit(session, str(user.id), "login", str(user.id))
            pair = self._issue_pair(session, user, uuid4())
            session.commit()
            return pair

    def refresh(self, raw_token: str) -> dict[str, object]:
        with self.factory() as session:
            current = session.get(RefreshRow, _hash(raw_token))
            if current is None:
                raise Problem(401, "No autenticado", "El refresh no es válido.")
            if current.revoked:
                self._revoke_family(session, current.family_id)
                self._audit(session, str(current.user_id), "refresh_reuse", str(current.family_id))
                session.commit()
                raise Problem(
                    401,
                    "No autenticado",
                    "El refresh ya fue usado y la sesión se cerró.",
                )
            if current.expires_at <= datetime.now(UTC):
                current.revoked = True
                session.commit()
                raise Problem(401, "No autenticado", "El refresh está vencido.")
            user = session.get(UserRow, current.user_id)
            if user is None or user.status != "ACTIVE":
                current.revoked = True
                session.commit()
                raise Problem(403, "Prohibido", "La cuenta está inactiva.")
            current.revoked = True
            self._audit(session, str(user.id), "refresh", str(user.id))
            pair = self._issue_pair(session, user, current.family_id)
            session.commit()
            return pair

    def logout(self, actor_id: UUID, raw_token: str | None) -> None:
        with self.factory() as session:
            if raw_token:
                current = session.get(RefreshRow, _hash(raw_token))
                if current is not None and current.user_id == actor_id:
                    current.revoked = True
            self._audit(session, str(actor_id), "logout", str(actor_id))
            session.commit()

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
        with self.factory() as session:
            if role == "DOCTOR" and (not specialty or not license_number):
                raise Problem(
                    422,
                    "Solicitud inválida",
                    "Un médico necesita especialidad y cédula ficticia.",
                )
            try:
                user = self._insert(
                    session,
                    email.lower(),
                    password,
                    full_name,
                    role,
                    specialty if role == "DOCTOR" else None,
                    license_number if role == "DOCTOR" else None,
                )
                self._audit(session, str(actor_id), "register", str(user.id))
                view = self.public_view(user)
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise Problem(409, "Conflicto", "Ese correo ya está registrado.") from exc
            return view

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
        with self.factory() as session:
            if role == "DOCTOR" and (not specialty or not license_number):
                raise Problem(
                    422,
                    "Solicitud inválida",
                    "Un médico necesita especialidad y cédula ficticia.",
                )
            try:
                user = self._insert(
                    session,
                    email.lower(),
                    password,
                    full_name,
                    role,
                    specialty if role == "DOCTOR" else None,
                    license_number if role == "DOCTOR" else None,
                )
                self._audit(session, str(user.id), "self_register", str(user.id))
                view = self.public_view(user)
                session.commit()
            except IntegrityError as exc:
                session.rollback()
                raise Problem(409, "Conflicto", "Ese correo ya está registrado.") from exc
            return view

    def change_password(self, user_id: UUID, current: str, new: str) -> None:
        with self.factory() as session:
            user = self._active_row(session, user_id)
            if not self._password_ok(user.password_hash, current):
                raise Problem(401, "No autenticado", "La contraseña actual no coincide.")
            if current == new:
                raise Problem(422, "Solicitud inválida", "La contraseña nueva debe ser distinta.")
            user.password_hash = self.hasher.hash(new)
            self._revoke_user(session, user.id)
            self._audit(session, str(user.id), "password_change", str(user.id))
            session.commit()

    def list_users(
        self,
        page: int,
        page_size: int,
        role: str | None,
        status: str | None,
    ) -> dict[str, object]:
        with self.factory() as session:
            query = select(UserRow)
            if role:
                query = query.where(UserRow.role == role)
            if status:
                query = query.where(UserRow.status == status)
            rows = session.scalars(query.order_by(UserRow.email)).all()
            return _page([self.public_view(user) for user in rows], page, page_size)

    def get_user(self, user_id: UUID) -> dict[str, object]:
        with self.factory() as session:
            user = session.get(UserRow, user_id)
            if user is None:
                raise Problem(404, "No encontrado", "El usuario no existe.")
            return self.public_view(user)

    def get_internal(self, user_id: UUID) -> dict[str, object]:
        with self.factory() as session:
            user = session.get(UserRow, user_id)
            if user is None:
                raise Problem(404, "No encontrado", "El usuario no existe.")
            return {
                "id": str(user.id),
                "full_name": user.full_name,
                "role": user.role,
                "status": user.status,
                "specialty": user.specialty if user.role == "DOCTOR" else None,
            }

    def update_account(
        self,
        actor: User,
        user_id: UUID,
        full_name: str | None,
        status: str | None,
        specialty: str | None,
        license_number: str | None,
    ) -> dict[str, object]:
        with self.factory() as session:
            target = session.get(UserRow, user_id)
            if target is None:
                raise Problem(404, "No encontrado", "El usuario no existe.")
            if actor.role == "ADMIN":
                if specialty is not None or license_number is not None:
                    raise Problem(403, "Prohibido", "El perfil profesional lo actualiza el médico.")
                if full_name is None and status is None:
                    raise Problem(422, "Solicitud inválida", "No hay cambios de cuenta.")
                if full_name is not None:
                    target.full_name = full_name
                if status is not None:
                    target.status = status
            elif actor.role == "DOCTOR" and actor.id == target.id:
                if full_name is not None or status is not None:
                    raise Problem(403, "Prohibido", "El médico no cambia datos de cuenta.")
                if specialty is None and license_number is None:
                    raise Problem(422, "Solicitud inválida", "No hay cambios de perfil.")
                if specialty is not None:
                    target.specialty = specialty
                if license_number is not None:
                    target.license_number = license_number
            else:
                raise Problem(403, "Prohibido", "No puedes modificar esta cuenta.")
            self._audit(session, str(actor.id), "user_update", str(target.id))
            view = self.public_view(target)
            session.commit()
            return view

    def change_role(
        self,
        actor_id: UUID,
        user_id: UUID,
        role: str,
        specialty: str | None,
        license_number: str | None,
    ) -> dict[str, object]:
        with self.factory() as session:
            if actor_id == user_id:
                raise Problem(403, "Prohibido", "Un usuario no puede cambiar su propio rol.")
            target = session.get(UserRow, user_id)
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
            self._revoke_user(session, target.id)
            self._audit(session, str(actor_id), "role_change", str(target.id))
            view = self.public_view(target)
            session.commit()
            return view

    def require_active(self, user_id: UUID, token_role: str) -> User:
        with self.factory() as session:
            user = session.get(UserRow, user_id)
            if user is None or user.status != "ACTIVE":
                raise Problem(401, "No autenticado", "La sesión ya no es válida.")
            if user.role != token_role:
                raise Problem(401, "No autenticado", "La sesión ya no coincide con la cuenta.")
            return self._as_user(user)

    def public_view(self, user: UserRow) -> dict[str, object]:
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

    def _insert(
        self,
        session: Session,
        email: str,
        password: str,
        full_name: str,
        role: str,
        specialty: str | None,
        license_number: str | None,
    ) -> UserRow:
        user = UserRow(
            id=uuid4(),
            email=email.lower(),
            full_name=full_name,
            password_hash=self.hasher.hash(password),
            role=role,
            status="ACTIVE",
            specialty=specialty,
            license_number=license_number,
            created_at=datetime.now(UTC),
        )
        session.add(user)
        session.flush()
        return user

    def _issue_pair(self, session: Session, user: UserRow, family_id: UUID) -> dict[str, object]:
        if self.settings.private_key is None:
            raise Problem(503, "No listo", "Auth no tiene clave privada.")
        raw = secrets.token_urlsafe(32)
        session.add(
            RefreshRow(
                token_hash=_hash(raw),
                user_id=user.id,
                family_id=family_id,
                expires_at=datetime.now(UTC) + timedelta(days=self.settings.refresh_days),
                revoked=False,
            )
        )
        access = issue_access(
            self.settings.private_key,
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

    def _password_ok(self, password_hash: str, password: str) -> bool:
        try:
            return self.hasher.verify(password_hash, password)
        except VerifyMismatchError:
            return False

    def _active_row(self, session: Session, user_id: UUID) -> UserRow:
        user = session.get(UserRow, user_id)
        if user is None or user.status != "ACTIVE":
            raise Problem(401, "No autenticado", "La sesión ya no es válida.")
        return user

    def _revoke_family(self, session: Session, family_id: UUID) -> None:
        rows = session.scalars(select(RefreshRow).where(RefreshRow.family_id == family_id))
        for item in rows:
            item.revoked = True

    def _revoke_user(self, session: Session, user_id: UUID) -> None:
        rows = session.scalars(select(RefreshRow).where(RefreshRow.user_id == user_id))
        for item in rows:
            item.revoked = True

    def _audit(self, session: Session, actor_id: str, action: str, resource: str) -> None:
        session.add(
            AuditRow(actor_id=actor_id, action=action, resource=resource, at=datetime.now(UTC))
        )

    def _as_user(self, row: UserRow) -> User:
        return User(
            id=row.id,
            email=row.email,
            full_name=row.full_name,
            password_hash=row.password_hash,
            role=row.role,
            status=row.status,
            specialty=row.specialty,
            license_number=row.license_number,
            created_at=row.created_at,
        )
