from datetime import datetime, timezone

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.expiration_service import expire_quote_if_due
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, NotFoundError, TokenInvalid
from app.domain.state_machine import (
    AJUSTE_SOLICITADO,
    ACEPTADA,
    COMMITABLE_STATES,
    ENVIADA,
    RECHAZADA,
    VENCIDA,
    VISTA,
    assert_transition,
)
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now

TARGETS = {"ACEPTAR": ACEPTADA, "RECHAZAR": RECHAZADA, "AJUSTAR": AJUSTE_SOLICITADO}


class PublicQuoteService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _token(self, token: str):
        row = self.db.execute(
            select(models.public_tokens).where(
                models.public_tokens.c.token_hash == TokenService.sha256(token),
                models.public_tokens.c.revoked_at.is_(None),
            )
        ).mappings().first()
        if not row:
            raise TokenInvalid("Enlace invǭlido o vencido")
        if row["state"] != "ENABLED" or row["expires_at_read"] <= utc_now():
            raise TokenInvalid("Enlace invǭlido o vencido")
        quote = self.db.execute(
            select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == row["tenant_id"],
                models.quote_versions.c.id == row["quote_version_id"],
            )
        ).mappings().first()
        if quote and expire_quote_if_due(self.db, quote, correlation_id="public-read"):
            self.db.commit()
            raise TokenInvalid("Enlace invǭlido o vencido")
        if row["expires_at_action"] <= utc_now():
            return row
        return row

    def quote(self, token: str) -> dict:
        token_row = self._token(token)
        quote = self.db.execute(
            select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == token_row["tenant_id"],
                models.quote_versions.c.id == token_row["quote_version_id"],
            )
        ).mappings().first()
        if not quote:
            raise TokenInvalid("Enlace inválido")
        snapshot_row = self.db.execute(
            select(models.quote_snapshots.c.payload_json).where(
                models.quote_snapshots.c.tenant_id == quote["tenant_id"],
                models.quote_snapshots.c.quote_version_id == quote["id"],
            )
        ).scalar_one_or_none()
        if not snapshot_row:
            raise NotFoundError("Cotización no disponible")
        import json

        snapshot = json.loads(snapshot_row)
        now = utc_now()
        valid_until = quote["valid_until"] or token_row["expires_at_action"]
        if quote["status"] in {ENVIADA, VISTA} and valid_until <= now:
            if expire_quote_if_due(self.db, quote, correlation_id="public-read"):
                self.db.commit()
                quote = self.db.execute(
                    select(models.quote_versions).where(
                        models.quote_versions.c.tenant_id == token_row["tenant_id"],
                        models.quote_versions.c.id == token_row["quote_version_id"],
                    )
                ).mappings().first()
        active = valid_until > now and quote["status"] in COMMITABLE_STATES
        qualified = "VALID" if active else "EXPIRED"
        self.db.execute(
            models.view_events.insert().values(
                id=TokenService.uuid4(),
                tenant_id=quote["tenant_id"],
                quote_version_id=quote["id"],
                occurred_at=now,
                qualified=qualified,
                created_at=now,
            )
        )
        updates = {
            "last_viewed_at": now,
            "view_count": int(quote["view_count"] or 0) + 1,
        }
        if not quote["first_viewed_at"]:
            updates["first_viewed_at"] = now
            if quote["status"] == ENVIADA:
                assert_transition(quote["status"], VISTA)
                updates["status"] = VISTA
        self.db.execute(
            update(models.quote_versions)
            .where(models.quote_versions.c.tenant_id == quote["tenant_id"], models.quote_versions.c.id == quote["id"])
            .values(**updates)
        )
        self.db.execute(
            update(models.public_tokens)
            .where(models.public_tokens.c.id == token_row["id"])
            .values(last_used_at=now)
        )
        self.db.commit()
        return {
            "quote_number": snapshot["quote_number"],
            "status": updates.get("status", quote["status"]),
            "customer_nombre": snapshot["customer"]["nombre"],
            "issue_date": snapshot["issue_date"],
            "valid_until": valid_until,
            "lines": snapshot["lines"],
            "additional_charges": snapshot.get("additionals", []),
            "totals": snapshot["totals"],
            "conditions": snapshot.get("conditions", ""),
            "can_respond": active,
            "can_request_adjustment": active,
        }

    def pdf(self, token: str) -> tuple[bytes, str]:
        token_row = self._token(token)
        document = self.db.execute(
            select(models.quote_documents).where(
                models.quote_documents.c.tenant_id == token_row["tenant_id"],
                models.quote_documents.c.quote_version_id == token_row["quote_version_id"],
            )
        ).mappings().first()
        if not document:
            raise NotFoundError("PDF no encontrado")
        return document["pdf_blob"], document["quote_number"]

    def respond(
        self,
        token: str | None,
        response_type: str,
        note: str | None,
        occurred_at: str | None,
        channel: str,
        idempotency_key: str,
        context: TenantContext | None = None,
        quote_id: str | None = None,
        tenant_id: str | None = None,
    ) -> dict:
        token_row = self._token(token) if token else None
        tenant_id = token_row["tenant_id"] if token_row else (tenant_id or (context.tenant_id if context else None))
        quote_id = quote_id or (token_row["quote_version_id"] if token_row else None)
        if not tenant_id or not quote_id:
            raise NotFoundError("Cotización no encontrada")
        quote = self.db.execute(
            select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == tenant_id, models.quote_versions.c.id == quote_id
            )
        ).mappings().first()
        if not quote:
            raise NotFoundError("Cotización no encontrada")
        if not token_row and context:
            if not context.is_admin and quote["seller_id"] != context.user_id:
                raise ConflictError("La cotización pertenece a otro vendedor")
        if token_row and token_row["expires_at_action"] <= utc_now():
            expire_quote_if_due(self.db, quote, correlation_id="public-response")
            self.db.commit()
            raise ConflictError("El enlace ya no permite responder")
        valid_until = quote.get("valid_until") or (token_row["expires_at_action"] if token_row else None)
        if quote["status"] in {ENVIADA, VISTA} and valid_until and valid_until <= utc_now():
            expire_quote_if_due(self.db, quote, correlation_id="public-response")
            self.db.commit()
            quote = self.db.execute(select(models.quote_versions).where(models.quote_versions.c.tenant_id == tenant_id, models.quote_versions.c.id == quote_id)).mappings().first()
        if quote["status"] not in COMMITABLE_STATES:
            raise ConflictError("La cotización ya fue respondida o no admite respuesta")
        if response_type in {"RECHAZAR", "AJUSTAR"} and not (note and note.strip()):
            raise ConflictError("Debe indicar un motivo", field="note", code="NOTE_REQUIRED")
        target = TARGETS[response_type]
        assert_transition(quote["status"], target)
        now = occurred_at or utc_now()
        response_id = TokenService.uuid4()
        key_hash = TokenService.sha256(idempotency_key)
        self.db.execute(
            models.responses.insert().values(
                id=response_id,
                tenant_id=tenant_id,
                quote_version_id=quote_id,
                public_token_id=token_row["id"] if token_row else None,
                actor_id=context.user_id if context else None,
                type=response_type,
                source="PUBLIC" if token_row else "MANUAL",
                channel=channel,
                note=note.strip() if note else None,
                occurred_at=now,
                idempotency_key=key_hash,
                created_at=utc_now(),
            )
        )
        self.db.execute(
            models.state_events.insert().values(
                id=TokenService.uuid4(),
                tenant_id=tenant_id,
                quote_version_id=quote_id,
                from_state=quote["status"],
                to_state=target,
                actor_type="PUBLIC" if token_row else "USER",
                actor_id=context.user_id if context else None,
                reason=note,
                occurred_at=now,
                correlation_id=context.correlation_id if context else "public",
                created_at=utc_now(),
            )
        )
        self.db.execute(
            update(models.quote_versions)
            .where(models.quote_versions.c.tenant_id == tenant_id, models.quote_versions.c.id == quote_id)
            .values(status=target, version=int(quote["version"]) + 1, updated_at=utc_now())
        )
        if token_row:
            self.db.execute(
                update(models.public_tokens)
                .where(models.public_tokens.c.id == token_row["id"])
                .values(state="REVOKED", revoked_at=utc_now())
            )
        if context:
            AuditService(AuditRepository(self.db), context.correlation_id).record(
                context, "QUOTE_RESPONSE_RECORDED", "quote_version", quote_id, after={"type": response_type}
            )
        self.db.commit()
        return {"status": target, "response_id": response_id}
