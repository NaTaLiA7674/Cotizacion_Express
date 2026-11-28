from datetime import datetime, timedelta, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.session import utc_now


class SessionStore:
    def create(self, db: Session, user_id: str, ttl_hours: int) -> tuple[str, str, str]:
        token = TokenService.opaque()
        csrf_token = TokenService.opaque(24)
        expires_at = (datetime.now(timezone.utc) + timedelta(hours=ttl_hours)).isoformat().replace("+00:00", "Z")
        db.execute(
            models.sessions.insert().values(
                id=TokenService.uuid4(),
                user_id=user_id,
                token_hash=TokenService.sha256(token),
                csrf_token_hash=TokenService.sha256(csrf_token),
                expires_at=expires_at,
                created_at=utc_now(),
            )
        )
        return token, csrf_token, expires_at

    def resolve(self, db: Session, token: str):
        statement = (
            select(models.users, models.sessions.c.id.label("session_id"))
            .join(models.sessions, models.sessions.c.user_id == models.users.c.id)
            .where(
                models.sessions.c.token_hash == TokenService.sha256(token),
                models.sessions.c.revoked_at.is_(None),
                models.sessions.c.expires_at > utc_now(),
            )
        )
        return db.execute(statement).mappings().first()

    def revoke(self, db: Session, token: str) -> None:
        db.execute(
            update(models.sessions)
            .where(models.sessions.c.token_hash == TokenService.sha256(token))
            .values(revoked_at=utc_now())
        )

    def revoke_all_for_user(self, db: Session, user_id: str) -> None:
        db.execute(
            update(models.sessions)
            .where(models.sessions.c.user_id == user_id, models.sessions.c.revoked_at.is_(None))
            .values(revoked_at=utc_now())
        )
