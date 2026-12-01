from datetime import datetime, timezone
from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.state_machine import VENCIDA, assert_transition
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.session import utc_now

EXPIRABLE = {"ENVIADA", "VISTA"}


def expire_quote_if_due(db: Session, quote_row, *, actor_type: str = "SYSTEM", actor_id: str | None = None, correlation_id: str = "system") -> bool:
    quote = dict(quote_row)
    if quote["status"] not in EXPIRABLE or not quote.get("valid_until"):
        return False
    if quote["valid_until"] > utc_now():
        return False
    current = db.execute(
        select(models.quote_versions.c.status, models.quote_versions.c.version).where(
            models.quote_versions.c.tenant_id == quote["tenant_id"],
            models.quote_versions.c.id == quote["id"],
        )
    ).mappings().first()
    if not current or current["status"] != quote["status"]:
        return False
    assert_transition(current["status"], VENCIDA)
    now = utc_now()
    db.execute(
        update(models.quote_versions)
        .where(
            models.quote_versions.c.tenant_id == quote["tenant_id"],
            models.quote_versions.c.id == quote["id"],
            models.quote_versions.c.status == quote["status"],
        )
        .values(status=VENCIDA, version=int(current["version"]) + 1, updated_at=now)
    )
    db.execute(
        update(models.public_tokens)
        .where(
            models.public_tokens.c.tenant_id == quote["tenant_id"],
            models.public_tokens.c.quote_version_id == quote["id"],
            models.public_tokens.c.revoked_at.is_(None),
        )
        .values(state="REVOKED", revoked_at=now)
    )
    db.execute(
        models.state_events.insert().values(
            id=TokenService.uuid4(),
            tenant_id=quote["tenant_id"],
            quote_version_id=quote["id"],
            from_state=quote["status"],
            to_state=VENCIDA,
            actor_type=actor_type,
            actor_id=actor_id,
            reason="Vigencia expirada",
            occurred_at=now,
            correlation_id=correlation_id,
            created_at=now,
        )
    )
    return True


def expire_due_quotes(db: Session, *, correlation_id: str = "system") -> int:
    now = utc_now()
    rows = db.execute(
        select(models.quote_versions).where(
            models.quote_versions.c.status.in_(tuple(EXPIRABLE)),
            models.quote_versions.c.valid_until.is_not(None),
            models.quote_versions.c.valid_until <= now,
            models.quote_versions.c.deleted_at.is_(None),
        )
    ).mappings().all()
    changed = 0
    for row in rows:
        if expire_quote_if_due(db, row, correlation_id=correlation_id):
            changed += 1
    if changed:
        db.commit()
    return changed
