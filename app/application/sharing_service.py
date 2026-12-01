from datetime import datetime, timedelta, timezone

from sqlalchemy import and_, select, update
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, NotFoundError, TokenInvalid
from app.domain.state_machine import (
    AJUSTE_SOLICITADO,
    ACEPTADA,
    CONVERTIDA,
    EMITIDA,
    ENVIADA,
    RECHAZADA,
    VENCIDA,
    VISTA,
    assert_transition,
    is_replaceable,
)
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now

ACTIVE_STATES = {EMITIDA, ENVIADA, VISTA, RECHAZADA, VENCIDA, AJUSTE_SOLICITADO}


class SharingService:
    def __init__(self, db: Session, public_base_url: str) -> None:
        self.db = db
        self.public_base_url = public_base_url.rstrip("/")

    def _quote(self, tenant_id: str, quote_id: str):
        row = self.db.execute(
            select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == tenant_id, models.quote_versions.c.id == quote_id
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("Cotización no encontrada")
        return row

    def _assert_owner(self, context: TenantContext, quote) -> None:
        if not context.is_admin and quote["seller_id"] != context.user_id:
            raise ConflictError("La cotización pertenece a otro vendedor")

    def _active_token(self, tenant_id: str, quote_id: str, include_disabled: bool = False):
        condition = and_(
            models.public_tokens.c.tenant_id == tenant_id,
            models.public_tokens.c.quote_version_id == quote_id,
            models.public_tokens.c.revoked_at.is_(None),
            models.public_tokens.c.expires_at_read > utc_now(),
        )
        if include_disabled:
            condition = and_(condition, models.public_tokens.c.state.in_(("ENABLED", "DISABLED")))
        else:
            condition = and_(condition, models.public_tokens.c.state == "ENABLED")
        return self.db.execute(select(models.public_tokens).where(condition)).mappings().first()

    def create_public_link(self, context: TenantContext, quote_id: str, reason: str | None) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        if quote["status"] not in ACTIVE_STATES:
            raise ConflictError("La cotización no admite enlace público")
        document = self.db.execute(
            select(models.quote_documents.c.quote_number).where(
                models.quote_documents.c.tenant_id == context.tenant_id,
                models.quote_documents.c.quote_version_id == quote_id,
            )
        ).scalar_one_or_none()
        if not document or not quote["valid_until"]:
            raise ConflictError("La cotización aún no está emitida")
        now = utc_now()
        self.db.execute(
            update(models.public_tokens)
            .where(
                models.public_tokens.c.tenant_id == context.tenant_id,
                models.public_tokens.c.quote_version_id == quote_id,
                models.public_tokens.c.revoked_at.is_(None),
            )
            .values(revoked_at=now, state="REVOKED")
        )
        token = TokenService.opaque()
        expires_action = datetime.fromisoformat(quote["valid_until"].replace("Z", "+00:00"))
        state = "ENABLED" if quote["status"] in {ENVIADA, VISTA} else "DISABLED"
        self.db.execute(
            models.public_tokens.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                token_hash=TokenService.sha256(token),
                token_prefix=token[:4],
                state=state,
                enabled_at=now if state == "ENABLED" else None,
                rotation_reason=reason or "USER_REQUEST",
                expires_at_read=(expires_action + timedelta(days=30)).isoformat().replace("+00:00", "Z"),
                expires_at_action=quote["valid_until"],
                created_at=now,
            )
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "TOKEN_ROTATED", "quote_version", quote_id, after={"reason": reason or "USER_REQUEST"}
        )
        self.db.commit()
        return {
            "quote_version_id": quote_id,
            "public_url": f"{self.public_base_url}/c/{token}",
            "public_token_state": state,
            "expires_at_action": quote["valid_until"],
        }

    def share(
        self,
        context: TenantContext,
        quote_id: str,
        expected: int,
        channel: str,
        recipient: str | None,
        note: str | None,
    ) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        if int(quote["version"]) != expected:
            from app.domain.errors import VersionConflict

            raise VersionConflict("La versión no coincide")
        if quote["status"] != EMITIDA:
            raise ConflictError("Solo se puede compartir una cotización emitida")
        token = self._active_token(context.tenant_id, quote_id, include_disabled=True)
        if not token:
            raise ConflictError("No existe token público vigente; use API-033")
        assert_transition(quote["status"], ENVIADA)
        skipped = None
        previous_id = quote["previous_version_id"]
        if previous_id:
            previous = self._quote(context.tenant_id, previous_id)
            if is_replaceable(previous["status"]):
                self.db.execute(
                    update(models.quote_versions)
                    .where(
                        models.quote_versions.c.tenant_id == context.tenant_id,
                        models.quote_versions.c.id == previous_id,
                    )
                    .values(status="REEMPLAZADA", version=int(previous["version"]) + 1, updated_at=utc_now())
                )
                self.db.execute(
                    update(models.public_tokens)
                    .where(
                        models.public_tokens.c.tenant_id == context.tenant_id,
                        models.public_tokens.c.quote_version_id == previous_id,
                        models.public_tokens.c.revoked_at.is_(None),
                    )
                    .values(state="REVOKED", revoked_at=utc_now())
                )
            elif previous["status"] in {ACEPTADA, CONVERTIDA}:
                skipped = "PREVIOUS_ACCEPTED"
        now = utc_now()
        sharing_id = TokenService.uuid4()
        self.db.execute(
            models.sharing_records.insert().values(
                id=sharing_id,
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                actor_id=context.user_id,
                channel=channel,
                recipient=recipient,
                note=note,
                shared_at=now,
                provider_verified=0,
                replacement_skipped_reason=skipped,
                created_at=now,
            )
        )
        self.db.execute(
            update(models.public_tokens)
            .where(models.public_tokens.c.id == token["id"])
            .values(state="ENABLED", enabled_at=now)
        )
        self.db.execute(
            models.state_events.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                from_state=quote["status"],
                to_state=ENVIADA,
                actor_type="USER",
                actor_id=context.user_id,
                occurred_at=now,
                correlation_id=context.correlation_id,
                created_at=now,
            )
        )
        self.db.execute(
            update(models.quote_versions)
            .where(models.quote_versions.c.tenant_id == context.tenant_id, models.quote_versions.c.id == quote_id)
            .values(status=ENVIADA, share_date=now, version=int(quote["version"]) + 1, updated_at=now)
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context,
            "QUOTE_SHARED",
            "quote_version",
            quote_id,
            after={"channel": channel, "replacement_skipped_reason": skipped},
        )
        self.db.commit()
        return {
            "quote_version_id": quote_id,
            "status": ENVIADA,
            "public_token_state": "ENABLED",
            "token_prefix": token["token_prefix"],
            "expires_at_read": token["expires_at_read"],
            "expires_at_action": token["expires_at_action"],
            "replaced_version_id": previous_id if skipped is None else None,
            "replacement_skipped_reason": skipped,
            "provider_verified": False,
        }

    def history(self, context: TenantContext, quote_id: str) -> list[dict]:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        rows = self.db.execute(
            select(models.sharing_records)
            .where(
                models.sharing_records.c.tenant_id == context.tenant_id,
                models.sharing_records.c.quote_version_id == quote_id,
            )
            .order_by(models.sharing_records.c.shared_at.desc())
        ).mappings().all()
        return [
            {
                "id": row["id"],
                "channel": row["channel"],
                "recipient": row["recipient"],
                "actor_id": row["actor_id"],
                "shared_at": row["shared_at"],
                "provider_verified": bool(row["provider_verified"]),
                "replacement_skipped_reason": row["replacement_skipped_reason"],
                "note": row["note"],
            }
            for row in rows
        ]
