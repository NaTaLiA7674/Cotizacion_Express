from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, NotFoundError
from app.domain.money import Money
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now


class CatalogService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def list_categories(self, tenant_id: str) -> list[dict]:
        rows = self.db.execute(
            select(models.categories).where(models.categories.c.tenant_id == tenant_id, models.categories.c.deleted_at.is_(None))
        ).mappings().all()
        return [dict(row) for row in rows]

    def create_category(self, context: TenantContext, payload: Any) -> dict:
        exists = self.db.execute(
            select(models.categories.c.id).where(
                models.categories.c.tenant_id == context.tenant_id, models.categories.c.name == payload.name
            )
        ).scalar_one_or_none()
        if exists:
            raise ConflictError("La categoría ya existe")
        category_id = TokenService.uuid4()
        self.db.execute(
            models.categories.insert().values(
                id=category_id,
                tenant_id=context.tenant_id,
                name=payload.name,
                position=payload.position,
                created_at=utc_now(),
            )
        )
        self.db.commit()
        return {"id": category_id, "name": payload.name, "position": payload.position}

    def list_taxes(self, tenant_id: str) -> list[dict]:
        rows = self.db.execute(
            select(models.taxes).where(models.taxes.c.tenant_id == tenant_id, models.taxes.c.deleted_at.is_(None))
        ).mappings().all()
        return [dict(row) for row in rows]

    def create_tax(self, context: TenantContext, payload: Any) -> dict:
        rate_bp = int(Money.from_string(payload.rate).amount * 100)
        tax_id = TokenService.uuid4()
        self.db.execute(
            models.taxes.insert().values(
                id=tax_id,
                tenant_id=context.tenant_id,
                name=payload.name,
                rate_bp=rate_bp,
                active=int(payload.active),
                created_at=utc_now(),
            )
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "TAX_CREATED", "tax", tax_id, after={"name": payload.name, "rate": payload.rate}
        )
        self.db.commit()
        return {"id": tax_id, "name": payload.name, "rate": f"{rate_bp / 100:.2f}", "active": payload.active}

    def list_items(self, tenant_id: str) -> list[dict]:
        rows = self.db.execute(
            select(models.catalog_items).where(
                models.catalog_items.c.tenant_id == tenant_id, models.catalog_items.c.deleted_at.is_(None)
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    def create_item(self, context: TenantContext, payload: Any) -> dict:
        exists = self.db.execute(
            select(models.catalog_items.c.id).where(
                models.catalog_items.c.tenant_id == context.tenant_id, models.catalog_items.c.sku == payload.sku
            )
        ).scalar_one_or_none()
        if exists:
            raise ConflictError("El SKU ya existe")
        item_id = TokenService.uuid4()
        self.db.execute(
            models.catalog_items.insert().values(
                id=item_id,
                tenant_id=context.tenant_id,
                category_id=payload.category_id,
                sku=payload.sku,
                name=payload.name,
                reference=payload.reference,
                unit=payload.unit,
                unit_price_cents=Money.from_string(payload.unit_price).to_cents(),
                default_tax_id=payload.default_tax_id,
                active=int(payload.active),
                created_at=utc_now(),
                updated_at=utc_now(),
            )
        )
        self.db.commit()
        return {
            "id": item_id,
            "category_id": payload.category_id,
            "sku": payload.sku,
            "name": payload.name,
            "reference": payload.reference,
            "unit": payload.unit,
            "unit_price_cents": Money.from_string(payload.unit_price).to_cents(),
            "default_tax_id": payload.default_tax_id,
            "active": int(payload.active),
        }

    def update_item(self, context: TenantContext, item_id: str, payload: Any) -> dict:
        item = self.db.execute(
            select(models.catalog_items).where(
                models.catalog_items.c.tenant_id == context.tenant_id, models.catalog_items.c.id == item_id
            )
        ).mappings().first()
        if not item:
            raise NotFoundError("Ítem no encontrado")
        values = payload.model_dump(exclude_unset=True)
        if "unit_price" in values:
            values["unit_price_cents"] = Money.from_string(values.pop("unit_price")).to_cents()
        if "active" in values:
            values["active"] = int(values["active"])
        self.db.execute(
            models.catalog_items.update()
            .where(models.catalog_items.c.id == item_id)
            .values(**values, updated_at=utc_now())
        )
        self.db.commit()
        return {**dict(item), **values}
