from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.tenant_context import TenantContext
from app.domain.errors import ConflictError, NotFoundError, VersionConflict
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

    def update_tax(self, context: TenantContext, tax_id: str, payload: Any) -> dict:
        row = self.db.execute(
            select(models.taxes).where(
                models.taxes.c.tenant_id == context.tenant_id,
                models.taxes.c.id == tax_id,
                models.taxes.c.deleted_at.is_(None),
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("Impuesto no encontrado")
        values = payload.model_dump(exclude_unset=True)
        if "rate" in values:
            values["rate_bp"] = int(Money.from_string(values.pop("rate")).amount * 100)
        if "active" in values:
            values["active"] = int(values["active"])
        if values:
            self.db.execute(
                update(models.taxes)
                .where(models.taxes.c.tenant_id == context.tenant_id, models.taxes.c.id == tax_id)
                .values(**values)
            )
            self.db.commit()
        row = self.db.execute(select(models.taxes).where(models.taxes.c.id == tax_id)).mappings().first()
        return {"id": row["id"], "name": row["name"], "rate": f"{row['rate_bp'] / 100:.2f}", "active": bool(row["active"])}

    def update_category(self, context: TenantContext, category_id: str, payload: Any) -> dict:
        row = self.db.execute(
            select(models.categories).where(
                models.categories.c.tenant_id == context.tenant_id,
                models.categories.c.id == category_id,
                models.categories.c.deleted_at.is_(None),
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("Categoría no encontrada")
        values = payload.model_dump(exclude_unset=True)
        if "name" in values:
            exists = self.db.execute(
                select(models.categories.c.id).where(
                    models.categories.c.tenant_id == context.tenant_id,
                    models.categories.c.name == values["name"],
                    models.categories.c.id != category_id,
                    models.categories.c.deleted_at.is_(None),
                )
            ).scalar_one_or_none()
            if exists:
                raise ConflictError("La categoría ya existe")
        if values.get("active") is False:
            values["deleted_at"] = utc_now()
        values.pop("active", None)
        if values:
            self.db.execute(
                update(models.categories)
                .where(models.categories.c.tenant_id == context.tenant_id, models.categories.c.id == category_id)
                .values(**values)
            )
            self.db.commit()
        row = self.db.execute(select(models.categories).where(models.categories.c.id == category_id)).mappings().first()
        return {"id": row["id"], "name": row["name"], "position": row["position"], "deleted_at": row["deleted_at"]}

    def list_items(self, tenant_id: str, include_inactive: bool = False) -> list[dict]:
        stmt = select(models.catalog_items).where(
            models.catalog_items.c.tenant_id == tenant_id, models.catalog_items.c.deleted_at.is_(None)
        )
        if not include_inactive:
            stmt = stmt.where(models.catalog_items.c.active == 1)
        rows = self.db.execute(stmt).mappings().all()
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
                description=payload.description,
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
            "description": payload.description,
            "reference": payload.reference,
            "unit": payload.unit,
            "unit_price_cents": Money.from_string(payload.unit_price).to_cents(),
            "default_tax_id": payload.default_tax_id,
            "active": int(payload.active),
        }

    def update_item(self, context: TenantContext, item_id: str, payload: Any, *, expected_version: int | None = None) -> dict:
        item = self.db.execute(
            select(models.catalog_items).where(
                models.catalog_items.c.tenant_id == context.tenant_id,
                models.catalog_items.c.id == item_id,
                models.catalog_items.c.deleted_at.is_(None),
            )
        ).mappings().first()
        if not item:
            raise NotFoundError("Ítem no encontrado")
        if expected_version is not None and int(item.get("version", 1)) != expected_version:
            raise VersionConflict("La versión no coincide")
        values = payload.model_dump(exclude_unset=True)
        if "unit_price" in values and values["unit_price"] is not None:
            values["unit_price_cents"] = Money.from_string(values.pop("unit_price")).to_cents()
        else:
            values.pop("unit_price", None)
        if "active" in values and values["active"] is not None:
            values["active"] = int(values["active"])
        if "sku" in values and values["sku"]:
            exists = self.db.execute(
                select(models.catalog_items.c.id).where(
                    models.catalog_items.c.tenant_id == context.tenant_id,
                    models.catalog_items.c.sku == values["sku"],
                    models.catalog_items.c.id != item_id,
                    models.catalog_items.c.deleted_at.is_(None),
                )
            ).scalar_one_or_none()
            if exists:
                raise ConflictError("El SKU ya existe")
        if values:
            values["version"] = int(item.get("version", 1)) + 1
            values["updated_at"] = utc_now()
            values["updated_by"] = context.user_id
            self.db.execute(
                models.catalog_items.update()
                .where(models.catalog_items.c.tenant_id == context.tenant_id, models.catalog_items.c.id == item_id)
                .values(**values)
            )
            self.db.commit()
        row = self.db.execute(select(models.catalog_items).where(models.catalog_items.c.id == item_id)).mappings().first()
        return dict(row)
