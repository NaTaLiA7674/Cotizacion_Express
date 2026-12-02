import re
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, ForbiddenError, NotFoundError
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now


def normalize_identification(value: str | None) -> str | None:
    if not value:
        return None
    return re.sub(r"[^0-9A-Za-z]", "", value).upper()


class CustomerService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def _telegram(self, tenant_id: str, customer_id: str) -> dict:
        link = self.db.execute(
            select(models.telegram_customer_links).where(
                models.telegram_customer_links.c.tenant_id == tenant_id,
                models.telegram_customer_links.c.customer_id == customer_id,
            )
        ).mappings().first()
        if link:
            return {"status": link["status"], "linked_at": link["linked_at"]}
        pending = self.db.execute(
            select(models.telegram_link_codes.c.id).where(
                models.telegram_link_codes.c.tenant_id == tenant_id,
                models.telegram_link_codes.c.customer_id == customer_id,
                models.telegram_link_codes.c.used_at.is_(None),
                models.telegram_link_codes.c.expires_at > utc_now(),
            )
        ).scalar_one_or_none()
        return {"status": "PENDING" if pending else "NONE", "linked_at": None}

    def _view(self, tenant_id: str, row: dict) -> dict:
        return {
            "id": row["id"],
            "nombre": row["nombre"],
            "customer_type": row["customer_type"],
            "nit": row["nit"],
            "email": row["email"],
            "telefono": row["telefono"],
            "direccion": row["direccion"],
            "telegram": self._telegram(tenant_id, row["id"]),
        }

    def list(self, tenant_id: str) -> list[dict]:
        rows = self.db.execute(
            select(models.customers).where(
                models.customers.c.tenant_id == tenant_id, models.customers.c.deleted_at.is_(None)
            )
        ).mappings().all()
        return [self._view(tenant_id, dict(row)) for row in rows]

    def get(self, tenant_id: str, customer_id: str) -> dict:
        row = self.db.execute(
            select(models.customers).where(
                models.customers.c.tenant_id == tenant_id,
                models.customers.c.id == customer_id,
                models.customers.c.deleted_at.is_(None),
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("Cliente no encontrado")
        return self._view(tenant_id, dict(row))

    def create(self, context: TenantContext, payload: Any) -> dict:
        if context.role != "SELLER":
            raise ForbiddenError("Solo los vendedores pueden registrar clientes")
        normalized = normalize_identification(payload.nit)
        now = utc_now()
        if normalized:
            exists = self.db.execute(
                select(models.customers.c.id).where(
                    models.customers.c.tenant_id == context.tenant_id,
                    models.customers.c.identification_normalized == normalized,
                    models.customers.c.deleted_at.is_(None),
                )
            ).scalar_one_or_none()
            if exists:
                raise ConflictError("Ya existe un cliente con esa identificación")
        customer_id = TokenService.uuid4()
        self.db.execute(
            models.customers.insert().values(
                id=customer_id,
                tenant_id=context.tenant_id,
                nombre=payload.nombre,
                customer_type=payload.customer_type,
                nit=payload.nit,
                identification_normalized=normalized,
                email=payload.email,
                telefono=payload.telefono,
                direccion=payload.direccion,
                created_at=now,
                created_by=context.user_id,
                updated_at=now,
                updated_by=context.user_id,
            )
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "CUSTOMER_CREATED", "customer", customer_id, after={"nombre": payload.nombre}
        )
        self.db.commit()
        return self.get(context.tenant_id, customer_id)

    def update(self, context: TenantContext, customer_id: str, payload: Any) -> dict:
        existing = self.get(context.tenant_id, customer_id)
        values = payload.model_dump(exclude_unset=True)
        if values.get("customer_type") is None:
            values.pop("customer_type")
        if "nit" in values:
            normalized = normalize_identification(values["nit"])
            values["identification_normalized"] = normalized
            if normalized:
                conflict = self.db.execute(
                    select(models.customers.c.id).where(
                        models.customers.c.tenant_id == context.tenant_id,
                        models.customers.c.identification_normalized == normalized,
                        models.customers.c.id != customer_id,
                        models.customers.c.deleted_at.is_(None),
                    )
                ).scalar_one_or_none()
                if conflict:
                    raise ConflictError("Ya existe un cliente con esa identificación")
        if values:
            self.db.execute(
                models.customers.update()
                .where(
                    models.customers.c.tenant_id == context.tenant_id,
                    models.customers.c.id == customer_id,
                    models.customers.c.deleted_at.is_(None),
                )
                .values(**values, updated_at=utc_now(), updated_by=context.user_id)
            )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "CUSTOMER_UPDATED", "customer", customer_id, before={"nombre": existing["nombre"]}, after=values
        )
        self.db.commit()
        return self.get(context.tenant_id, customer_id)

    def delete(self, context: TenantContext, customer_id: str) -> None:
        existing = self.get(context.tenant_id, customer_id)
        now = utc_now()
        self.db.execute(
            models.customers.update()
            .where(
                models.customers.c.tenant_id == context.tenant_id,
                models.customers.c.id == customer_id,
                models.customers.c.deleted_at.is_(None),
            )
            .values(deleted_at=now, updated_at=now, updated_by=context.user_id)
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "CUSTOMER_DELETED", "customer", customer_id, before={"nombre": existing["nombre"]}
        )
        self.db.commit()
