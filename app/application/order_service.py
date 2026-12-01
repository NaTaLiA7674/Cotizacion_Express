import json

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, NotFoundError, VersionConflict
from app.domain.numbering import next_number
from app.domain.state_machine import ACEPTADA, CONVERTIDA
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now

ORDER_ALLOWED = {
    "PENDIENTE": {"EN_PROCESO", "CANCELADO"},
    "EN_PROCESO": {"COMPLETADO", "CANCELADO"},
    "COMPLETADO": set(),
    "CANCELADO": set(),
}

LEGACY_TO_CANONICAL = {
    "CONFIRMADO": "EN_PROCESO",
    "FACTURADO": "COMPLETADO",
    "ANULADO": "CANCELADO",
}


class OrderService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _quote(self, tenant_id: str, quote_id: str):
        row = self.db.execute(
            select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == tenant_id, models.quote_versions.c.id == quote_id
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("Cotización no encontrada")
        return row

    def _view(self, row) -> dict:
        snapshot = json.loads(row["snapshot_json"]) if row["snapshot_json"] else {}
        return {
            "id": row["id"],
            "order_number": row["order_number"],
            "quote_version_id": row["quote_version_id"],
            "quote_code": snapshot.get("quote_number", ""),
            "customer_name": (snapshot.get("customer") or {}).get("nombre", ""),
            "state": row["state"],
            "legacy_state": row.get("legacy_state"),
            "total_cents": row["total_cents"],
            "version": row["version"],
            "created_at": row["created_at"],
        }

    def convert(self, context: TenantContext, quote_id: str) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        if quote["status"] != ACEPTADA:
            raise ConflictError("Solo se puede convertir una cotización aceptada")
        if not context.is_admin and quote["seller_id"] != context.user_id:
            raise ConflictError("La cotización pertenece a otro vendedor")
        snapshot = self.db.execute(
            select(models.quote_snapshots.c.payload_json).where(
                models.quote_snapshots.c.tenant_id == context.tenant_id,
                models.quote_snapshots.c.quote_version_id == quote_id,
            )
        ).scalar_one_or_none()
        if not snapshot:
            raise ConflictError("La cotización no tiene snapshot oficial")
        config = self.db.execute(
            select(models.tenant_settings.c.order_prefix).where(models.tenant_settings.c.tenant_id == context.tenant_id)
        ).scalar_one_or_none()
        now = utc_now()
        year = int(now[:4])
        value = next_number(self.db, context.tenant_id, "ORDER", year)
        order_id = TokenService.uuid4()
        order_number = f"{(config or 'PED')}-{year}-{value:04d}"
        self.db.execute(
            models.orders.insert().values(
                id=order_id,
                tenant_id=context.tenant_id,
                order_number=order_number,
                quote_version_id=quote_id,
                state="PENDIENTE",
                legacy_state=None,
                version=1,
                total_cents=quote["total_cents"],
                snapshot_json=snapshot,
                created_at=now,
                created_by=context.user_id,
                updated_at=now,
                updated_by=context.user_id,
            )
        )
        self.db.execute(
            models.state_events.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                from_state=quote["status"],
                to_state=CONVERTIDA,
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
            .values(status=CONVERTIDA, version=int(quote["version"]) + 1, updated_at=now)
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "ORDER_CREATED", "order", order_id, after={"order_number": order_number}
        )
        self.db.commit()
        return self._view(
            self.db.execute(
                select(models.orders).where(models.orders.c.tenant_id == context.tenant_id, models.orders.c.id == order_id)
            ).mappings().first()
        )

    def list(self, tenant_id: str) -> list[dict]:
        rows = self.db.execute(
            select(models.orders).where(models.orders.c.tenant_id == tenant_id, models.orders.c.deleted_at.is_(None))
        ).mappings().all()
        return [self._view(row) for row in rows]

    def get(self, tenant_id: str, order_id: str) -> dict:
        row = self.db.execute(
            select(models.orders).where(models.orders.c.tenant_id == tenant_id, models.orders.c.id == order_id)
        ).mappings().first()
        if not row:
            raise NotFoundError("Pedido no encontrado")
        return self._view(row)

    def update_state(self, context: TenantContext, order_id: str, expected: int, state: str, reason: str | None) -> dict:
        row = self.db.execute(
            select(models.orders).where(models.orders.c.tenant_id == context.tenant_id, models.orders.c.id == order_id)
        ).mappings().first()
        if not row:
            raise NotFoundError("Pedido no encontrado")
        if int(row["version"]) != expected:
            raise VersionConflict("La versión no coincide")
        state = LEGACY_TO_CANONICAL.get(state, state)
        if state not in ORDER_ALLOWED.get(row["state"], set()):
            raise ConflictError("Transición de pedido inválida")
        now = utc_now()
        self.db.execute(
            update(models.orders)
            .where(models.orders.c.tenant_id == context.tenant_id, models.orders.c.id == order_id)
            .values(
                state=state,
                legacy_state=None,
                version=int(row["version"]) + 1,
                updated_at=now,
                cancellation_reason=reason if state == "CANCELADO" else None,
            )
        )
        self.db.execute(
            models.order_events.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                order_id=order_id,
                from_state=row["state"],
                to_state=state,
                actor_id=context.user_id,
                reason=reason,
                occurred_at=now,
                created_at=now,
            )
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "ORDER_STATE_CHANGED", "order", order_id, after={"state": state}
        )
        self.db.commit()
        return self.get(context.tenant_id, order_id)
