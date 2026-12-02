from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from ipaddress import IPv4Address, IPv6Address, ip_address

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.tenant_context import TenantContext
from app.domain.errors import RateLimitExceeded, UnauthorizedError, ValidationError
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.session import utc_now
from app.infrastructure.security.password_hasher import PasswordHasher
from app.infrastructure.security.session_store import SessionStore
from app.settings import Settings


@dataclass
class LoginResult:
    user_id: str
    role: str
    tenant_id: str | None
    csrf_token: str
    session_token: str
    must_change_password: bool


def ip_bucket(ip: str | None) -> str:
    if not ip:
        return "unknown"
    try:
        address = ip_address(ip)
    except ValueError:
        return TokenService.sha256(ip)[:24]
    if isinstance(address, IPv4Address):
        parts = str(address).split(".")
        return ".".join(parts[:3]) + ".0/24"
    if isinstance(address, IPv6Address):
        return TokenService.sha256(str(address)[:12])[:24]
    return "unknown"


class LoginAttemptService:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _window() -> str:
        now = datetime.now(timezone.utc)
        return now.replace(minute=0, second=0, microsecond=0).isoformat().replace("+00:00", "Z")

    def ensure_allowed(self, email: str, ip: str | None) -> None:
        row = self.db.execute(
            select(models.login_attempts).where(
                models.login_attempts.c.email_hash == TokenService.sha256(email.lower()),
                models.login_attempts.c.ip_bucket == ip_bucket(ip),
                models.login_attempts.c.window_start == self._window(),
            )
        ).mappings().first()
        if row and row["blocked_until"] and row["blocked_until"] > utc_now():
            raise RateLimitExceeded(retry_after=900)

    def record_failure(self, email: str, ip: str | None) -> None:
        email_hash = TokenService.sha256(email.lower())
        bucket = ip_bucket(ip)
        window = self._window()
        row = self.db.execute(
            select(models.login_attempts).where(
                models.login_attempts.c.email_hash == email_hash,
                models.login_attempts.c.ip_bucket == bucket,
                models.login_attempts.c.window_start == window,
            )
        ).mappings().first()
        count = int(row["attempt_count"]) + 1 if row else 1
        blocked_until = None
        if count >= 6:
            blocked_until = (datetime.now(timezone.utc) + timedelta(minutes=15)).isoformat().replace("+00:00", "Z")
        if row:
            self.db.execute(
                models.login_attempts.update()
                .where(
                    models.login_attempts.c.email_hash == email_hash,
                    models.login_attempts.c.ip_bucket == bucket,
                    models.login_attempts.c.window_start == window,
                )
                .values(attempt_count=count, blocked_until=blocked_until)
            )
        else:
            self.db.execute(
                models.login_attempts.insert().values(
                    email_hash=email_hash,
                    ip_bucket=bucket,
                    window_start=window,
                    attempt_count=count,
                    blocked_until=blocked_until,
                )
            )
        self.db.commit()

    def clear(self, email: str, ip: str | None) -> None:
        self.db.execute(
            models.login_attempts.delete().where(
                models.login_attempts.c.email_hash == TokenService.sha256(email.lower()),
                models.login_attempts.c.ip_bucket == ip_bucket(ip),
            )
        )


class AuthService:
    def __init__(self, db: Session, settings: Settings, password_hasher: PasswordHasher | None = None) -> None:
        self.db = db
        self.settings = settings
        self.hasher = password_hasher or PasswordHasher()
        self.sessions = SessionStore()
        self.attempts = LoginAttemptService(db)

    def login(self, email: str, password: str, ip: str | None) -> LoginResult:
        self.attempts.ensure_allowed(email, ip)
        user = self.db.execute(
            select(models.users).where(models.users.c.email == email.lower())
        ).mappings().first()
        valid = bool(user and self.hasher.verify(user["password_hash"], password))
        if not valid or user["state"] != "ACTIVE":
            self.attempts.record_failure(email, ip)
            raise UnauthorizedError("Credenciales inválidas")
        if user["tenant_id"]:
            tenant = self.db.execute(
                select(models.tenants.c.activo).where(models.tenants.c.id == user["tenant_id"])
            ).scalar_one_or_none()
            if tenant != 1:
                raise UnauthorizedError("Negocio inactivo")
        self.attempts.clear(email, ip)
        session_token, csrf_token, _ = self.sessions.create(self.db, user["id"], self.settings.session_ttl_hours)
        self.db.commit()
        return LoginResult(
            user_id=user["id"],
            role=user["role"],
            tenant_id=user["tenant_id"],
            csrf_token=csrf_token,
            session_token=session_token,
            must_change_password=bool(user["must_change_password"]),
        )

    def logout(self, token: str) -> None:
        self.sessions.revoke(self.db, token)
        self.db.commit()

    def context(self, token: str, correlation_id: str) -> TenantContext:
        row = self.sessions.resolve(self.db, token)
        if not row:
            raise UnauthorizedError("Sesión ausente o expirada")
        return TenantContext(
            tenant_id=row["tenant_id"] or "PLATFORM",
            user_id=row["id"],
            role=row["role"],
            correlation_id=correlation_id,
            must_change_password=bool(row["must_change_password"]),
        )

    def change_password(self, context: TenantContext, current_password: str, new_password: str) -> None:
        user = self.db.execute(
            select(models.users).where(models.users.c.id == context.user_id)
        ).mappings().first()
        if not user or not self.hasher.verify(user["password_hash"], current_password):
            raise UnauthorizedError("La contraseña actual no es correcta")
        if current_password == new_password:
            raise ValidationError("La nueva contraseña debe ser diferente")
        self.db.execute(
            models.users.update()
            .where(models.users.c.id == context.user_id)
            .values(
                password_hash=self.hasher.hash(new_password),
                must_change_password=0,
                updated_at=utc_now(),
            )
        )
        self.db.commit()
