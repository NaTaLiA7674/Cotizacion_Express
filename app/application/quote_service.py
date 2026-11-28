import json
from datetime import datetime, timedelta, timezone
from hashlib import sha256
from types import SimpleNamespace
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.application.audit_service import AuditService
from app.application.tenant_context import TenantContext
from app.domain import calculator
from app.domain.calculator import AdditionalInput, LineInput, QuoteCalculationInput
from app.domain.errors import ConflictError, ForbiddenError, InvalidStateTransition, NotFoundError, ValidationError, VersionConflict
from app.domain.money import Money, rate_from_string
from app.domain.numbering import next_number
from app.domain.ports import PdfPort
from app.domain.state_machine import (
    AJUSTE_SOLICITADO,
    ANULADA,
    BORRADOR,
    EMITIDA,
    ENVIADA,
    RECHAZADA,
    VENCIDA,
    VISTA,
    assert_transition,
    can_create_new_version,
)
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.repositories import AuditRepository
from app.infrastructure.db.session import utc_now
from app.infrastructure.pdf.reportlab_renderer import reportlab_renderer

BOGOTA = timezone(timedelta(hours=-5), "COT")


def money_view(value: Money) -> dict:
    return {"amount": value.to_string(), "currency": value.currency}


def global_bp_from(discount: Any) -> int:
    if not discount or getattr(discount, "type", None) != "PERCENT":
        return 0
    return rate_from_string(str(discount.value))


def as_obj(value: Any) -> Any:
    if hasattr(value, "model_dump"):
        return as_obj(value.model_dump())
    if isinstance(value, dict):
        return SimpleNamespace(**{key: as_obj(item) for key, item in value.items()})
    if isinstance(value, (list, tuple)):
        return [as_obj(item) for item in value]
    return value


class QuoteService:
    def __init__(self, db: Session, settings: Any, pdf: PdfPort | None = None) -> None:
        self.db = db
        self.settings = settings
        self.pdf_port = pdf or reportlab_renderer

    def _quote(self, tenant_id: str, quote_id: str):
        row = self.db.execute(
            select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == tenant_id,
                models.quote_versions.c.id == quote_id,
                models.quote_versions.c.deleted_at.is_(None),
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("Cotización no encontrada")
        return row

    def _lines(self, tenant_id: str, quote_id: str) -> list[dict]:
        rows = self.db.execute(
            select(models.quote_lines).where(
                models.quote_lines.c.tenant_id == tenant_id, models.quote_lines.c.quote_version_id == quote_id
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    def _additionals(self, tenant_id: str, quote_id: str) -> list[dict]:
        rows = self.db.execute(
            select(models.quote_additionals).where(
                models.quote_additionals.c.tenant_id == tenant_id,
                models.quote_additionals.c.quote_version_id == quote_id,
            )
        ).mappings().all()
        return [dict(row) for row in rows]

    def _input(self, payload: Any) -> QuoteCalculationInput:
        data = as_obj(payload)
        lines = []
        for item in getattr(data, "lines", None) or []:
            discount = getattr(item, "line_discount", None)
            lines.append(
                LineInput(
                    description=item.description,
                    quantity=item.quantity,
                    unit_price=Money.from_string(item.unit_price.amount, item.unit_price.currency),
                    discount_type=discount.type if discount else "PERCENT",
                    discount_value=discount.value if discount else "0.00",
                    tax_rate=item.tax_rate,
                    unit=item.unit or "unidad",
                    catalog_item_id=getattr(item, "catalog_item_id", None),
                )
            )
        additionals = []
        for item in getattr(data, "additional_charges", None) or []:
            additionals.append(
                AdditionalInput(
                    description=item.description,
                    amount=Money.from_string(item.amount.amount, item.amount.currency),
                    taxable=item.taxable,
                    tax_rate=item.tax_rate if item.taxable else "0.00",
                    kind=item.kind or "OTRO",
                    unit=item.unit or "unidad",
                )
            )
        discount = getattr(data, "global_discount", None)
        global_discount = discount.value if discount else "0.00"
        if discount and discount.type != "PERCENT":
            raise ValidationError("El descuento global solo puede ser porcentual")
        return QuoteCalculationInput(lines=lines, additionals=additionals, global_discount=global_discount)

    def _recalculate_stored(self, tenant_id: str, quote_id: str) -> calculator.QuoteCalculationResult:
        lines = []
        for row in self._lines(tenant_id, quote_id):
            value = row["discount_value"]
            lines.append(
                LineInput(
                    description=row["description"],
                    quantity=row["quantity"],
                    unit_price=Money.from_cents(row["unit_price_cents"]),
                    discount_type=row["discount_type"],
                    discount_value=value,
                    tax_rate=f"{row['tax_rate_bp'] / 100:.2f}",
                    unit=row["unit"],
                    catalog_item_id=row["catalog_item_id"],
                    position=row["position"],
                )
            )
        additionals = []
        for row in self._additionals(tenant_id, quote_id):
            additionals.append(
                AdditionalInput(
                    description=row["description"],
                    amount=Money.from_cents(row["amount_cents"]),
                    taxable=bool(row["taxable"]),
                    tax_rate=f"{row['tax_rate_bp'] / 100:.2f}",
                    kind=row["kind"],
                    unit=row["unit"],
                    position=row["position"],
                )
            )
        quote = self._quote(tenant_id, quote_id)
        global_bp = quote["global_discount_bp"]
        return calculator.calculate(
            QuoteCalculationInput(
                lines=lines,
                additionals=additionals,
                global_discount=f"{global_bp / 100:.2f}",
            )
        )

    def _assert_owner(self, context: TenantContext, quote) -> None:
        if not context.is_admin and quote["seller_id"] != context.user_id:
            raise ForbiddenError("La cotización pertenece a otro vendedor")

    def _assert_version(self, quote, expected: int) -> None:
        if int(quote["version"]) != expected:
            raise VersionConflict("La versión no coincide")

    def _totals_view(self, result: calculator.QuoteCalculationResult) -> dict:
        return {
            "subtotal": money_view(result.totals.subtotal),
            "line_discounts": money_view(result.totals.line_discounts),
            "global_discount": money_view(result.totals.global_discount),
            "taxable_base": money_view(result.totals.taxable_base),
            "taxes": money_view(result.totals.taxes),
            "total": money_view(result.totals.total),
        }

    def _lines_view(self, tenant_id: str, quote_id: str) -> list[dict]:
        rows = sorted(self._lines(tenant_id, quote_id), key=lambda row: row["position"])
        return [
            {
                "id": row["id"],
                "catalog_item_id": row["catalog_item_id"],
                "description": row["description"],
                "unit": row["unit"],
                "quantity": row["quantity"],
                "unit_price": money_view(Money.from_cents(row["unit_price_cents"])),
                "discount": money_view(Money.from_cents(row["line_discount_cents"])),
                "line_total": money_view(Money.from_cents(row["line_total_cents"])),
                "tax_rate": f"{row['tax_rate_bp'] / 100:.2f}",
            }
            for row in rows
        ]

    def _token_state(self, tenant_id: str, quote_id: str) -> str | None:
        row = self.db.execute(
            select(models.public_tokens.c.state)
            .where(
                models.public_tokens.c.tenant_id == tenant_id,
                models.public_tokens.c.quote_version_id == quote_id,
                models.public_tokens.c.revoked_at.is_(None),
            )
            .order_by(models.public_tokens.c.created_at.desc())
        ).scalar_one_or_none()
        return row

    def _view(self, quote, result: calculator.QuoteCalculationResult | None = None) -> dict:
        tenant_id = quote["tenant_id"]
        result = result or self._recalculate_stored(tenant_id, quote["id"])
        document = self.db.execute(
            select(models.quote_documents.c.quote_number).where(
                models.quote_documents.c.tenant_id == tenant_id,
                models.quote_documents.c.quote_version_id == quote["id"],
            )
        ).scalar_one_or_none()
        return {
            "id": quote["id"],
            "base_id": quote["base_id"],
            "version_number": quote["version_number"],
            "status": quote["status"],
            "quote_number": document,
            "customer_id": quote["customer_id"],
            "seller_id": quote["seller_id"],
            "issue_date": quote["issue_date"],
            "share_date": quote["share_date"],
            "created_at": quote["created_at"],
            "updated_at": quote["updated_at"],
            "valid_until": quote["valid_until"],
            "conditions": quote["conditions"],
            "notes": quote["notes"],
            "lines": self._lines_view(tenant_id, quote["id"]),
            "totals": self._totals_view(result),
            "version": quote["version"],
            "has_pdf": bool(document),
            "public_token_state": self._token_state(tenant_id, quote["id"]),
            "global_discount_bp": quote["global_discount_bp"],
        }

    def _insert_lines(self, tenant_id: str, quote_id: str, result: calculator.QuoteCalculationResult) -> None:
        for line in result.lines:
            self.db.execute(
                models.quote_lines.insert().values(
                    id=TokenService.uuid4(),
                    tenant_id=tenant_id,
                    quote_version_id=quote_id,
                    catalog_item_id=line.catalog_item_id,
                    description=line.description,
                    unit=line.unit,
                    quantity=line.quantity,
                    unit_price_cents=line.unit_price.to_cents(),
                    discount_type=line.discount_type,
                    discount_value=line.discount_value,
                    tax_rate_bp=line.tax_rate_bp,
                    line_base_cents=line.line_base.to_cents(),
                    line_discount_cents=line.line_discount.to_cents(),
                    line_tax_cents=line.line_tax.to_cents(),
                    line_total_cents=line.line_total.to_cents(),
                    position=line.position,
                    created_at=utc_now(),
                )
            )
        for additional in result.additionals:
            self.db.execute(
                models.quote_additionals.insert().values(
                    id=TokenService.uuid4(),
                    tenant_id=tenant_id,
                    quote_version_id=quote_id,
                    kind=additional.kind,
                    description=additional.description,
                    unit=additional.unit,
                    amount_cents=additional.amount.to_cents(),
                    taxable=int(additional.taxable),
                    tax_rate_bp=additional.tax_rate_bp,
                    line_base_cents=additional.amount.to_cents(),
                    line_discount_cents=0,
                    line_tax_cents=additional.tax.to_cents(),
                    line_total_cents=additional.total.to_cents(),
                    position=additional.position,
                    created_at=utc_now(),
                )
            )

    def _assert_references(self, context: TenantContext, customer_id: str, seller_id: str) -> None:
        customer = self.db.execute(
            select(models.customers.c.id).where(
                models.customers.c.tenant_id == context.tenant_id,
                models.customers.c.id == customer_id,
                models.customers.c.deleted_at.is_(None),
            )
        ).scalar_one_or_none()
        seller = self.db.execute(
            select(models.users.c.id).where(
                models.users.c.tenant_id == context.tenant_id,
                models.users.c.id == seller_id,
                models.users.c.state == "ACTIVE",
            )
        ).scalar_one_or_none()
        if not customer or not seller:
            raise NotFoundError("Cliente o vendedor no encontrado")
        if not context.is_admin and seller_id != context.user_id:
            raise ForbiddenError("Solo puede crear cotizaciones propias")

    def create(self, context: TenantContext, payload: Any) -> dict:
        self._assert_references(context, payload.customer_id, payload.seller_id)
        result = calculator.calculate(self._input(payload))
        valid_until = self._valid_until(
            context.tenant_id, getattr(payload, "valid_until", None), self._tenant_settings(context.tenant_id)
        )
        now = utc_now()
        base_id = TokenService.uuid4()
        quote_id = TokenService.uuid4()
        self.db.execute(
            models.quote_bases.insert().values(
                id=base_id,
                tenant_id=context.tenant_id,
                created_at=now,
                created_by=context.user_id,
                updated_at=now,
                updated_by=context.user_id,
            )
        )
        self.db.execute(
            models.quote_versions.insert().values(
                id=quote_id,
                tenant_id=context.tenant_id,
                base_id=base_id,
                version_number=1,
                status=BORRADOR,
                customer_id=payload.customer_id,
                seller_id=payload.seller_id,
                global_discount_bp=global_bp_from(payload.global_discount),
                conditions=payload.conditions,
                notes=payload.notes,
                valid_until=valid_until,
                total_cents=result.totals.total.to_cents(),
                version=1,
                created_at=now,
                created_by=context.user_id,
                updated_at=now,
                updated_by=context.user_id,
            )
        )
        self._insert_lines(context.tenant_id, quote_id, result)
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "QUOTE_DRAFT_CREATED", "quote_version", quote_id, after={"total": result.totals.total.to_string()}
        )
        self.db.commit()
        return self._view(self._quote(context.tenant_id, quote_id), result)

    def update(self, context: TenantContext, quote_id: str, expected: int, payload: Any) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        self._assert_version(quote, expected)
        if quote["status"] != BORRADOR:
            raise ConflictError("Solo se puede editar un borrador")
        values = payload.model_dump(exclude_unset=True)
        if "customer_id" in values or "seller_id" in values:
            self._assert_references(
                context,
                values.get("customer_id", quote["customer_id"]),
                values.get("seller_id", quote["seller_id"]),
            )
        current_result = self._recalculate_stored(context.tenant_id, quote_id)
        merged = QuotePayloadStub(
            payload,
            quote,
            current_result,
            preserve_global="global_discount" not in values,
        )
        result = calculator.calculate(self._input(merged))
        self.db.execute(
            models.quote_lines.delete().where(
                models.quote_lines.c.tenant_id == context.tenant_id,
                models.quote_lines.c.quote_version_id == quote_id,
            )
        )
        self.db.execute(
            models.quote_additionals.delete().where(
                models.quote_additionals.c.tenant_id == context.tenant_id,
                models.quote_additionals.c.quote_version_id == quote_id,
            )
        )
        self._insert_lines(context.tenant_id, quote_id, result)
        update_values = {
            "customer_id": merged.customer_id,
            "seller_id": merged.seller_id,
            "conditions": merged.conditions,
            "notes": merged.notes,
            "global_discount_bp": global_bp_from(merged.global_discount),
            "total_cents": result.totals.total.to_cents(),
            "version": int(quote["version"]) + 1,
            "updated_at": utc_now(),
            "updated_by": context.user_id,
        }
        if "valid_until" in values:
            update_values["valid_until"] = self._valid_until(
                context.tenant_id, values["valid_until"], self._tenant_settings(context.tenant_id)
            )
        self.db.execute(
            update(models.quote_versions)
            .where(models.quote_versions.c.tenant_id == context.tenant_id, models.quote_versions.c.id == quote_id)
            .values(**update_values)
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "QUOTE_DRAFT_UPDATED", "quote_version", quote_id, after={"total": result.totals.total.to_string()}
        )
        self.db.commit()
        return self._view(self._quote(context.tenant_id, quote_id), result)

    def preview(self, context: TenantContext, quote_id: str) -> bytes:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        result = self._recalculate_stored(context.tenant_id, quote_id)
        snapshot = self._snapshot(context.tenant_id, quote, result, "PREVIEW")
        return self.pdf_port.render(snapshot, {**self._tenant_settings(context.tenant_id), "preview": True})

    def _tenant_settings(self, tenant_id: str) -> dict:
        row = self.db.execute(
            select(models.tenants, models.tenant_settings)
            .join(models.tenant_settings, models.tenant_settings.c.tenant_id == models.tenants.c.id)
            .where(models.tenants.c.id == tenant_id)
        ).mappings().first()
        if not row:
            raise NotFoundError("Configuración no encontrada")
        return {
            "razon_social": row["razon_social"],
            "nit": row["nit"],
            "direccion": row["direccion"],
            "telefono_contacto": row["telefono_contacto"],
            "email_contacto": row["email_contacto"],
            "primary_color": row["primary_color"],
            "conditions": row["conditions"],
            "logo_blob": row["logo_blob"],
            "days_valid": row["days_valid"],
            "quote_prefix": row["quote_prefix"],
        }

    def _valid_until(self, tenant_id: str, value: str | None, config: dict) -> str:
        if value:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
            if parsed.tzinfo is None:
                parsed = parsed.replace(tzinfo=BOGOTA)
            return parsed.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")
        local = datetime.now(BOGOTA) + timedelta(days=int(config["days_valid"]))
        local = local.replace(hour=23, minute=59, second=59, microsecond=0)
        return local.astimezone(timezone.utc).isoformat().replace("+00:00", "Z")

    def _snapshot(self, tenant_id: str, quote, result: calculator.QuoteCalculationResult, number: str) -> dict:
        customer = self.db.execute(
            select(models.customers).where(
                models.customers.c.tenant_id == tenant_id, models.customers.c.id == quote["customer_id"]
            )
        ).mappings().first()
        seller = self.db.execute(
            select(models.users).where(models.users.c.tenant_id == tenant_id, models.users.c.id == quote["seller_id"])
        ).mappings().first()
        config = self._tenant_settings(tenant_id)
        payload = {
            "quote_number": number,
            "version": quote["version_number"],
            "customer": {"id": quote["customer_id"], "nombre": customer["nombre"], "nit": customer["nit"]},
            "seller": {"id": quote["seller_id"], "nombre": seller["full_name"]},
            "tenant": {
                "razon_social": config["razon_social"],
                "nit": config["nit"],
                "direccion": config["direccion"],
                "telefono_contacto": config["telefono_contacto"],
                "email_contacto": config["email_contacto"],
                "color": config["primary_color"],
                "conditions": config["conditions"],
            },
            "issue_date": datetime.now(BOGOTA).date().isoformat(),
            "valid_until": quote["valid_until"],
            "lines": [
                {
                    "description": line.description,
                    "unit": line.unit,
                    "quantity": line.quantity,
                    "unit_price": line.unit_price.to_string(),
                    "line_total": line.line_total.to_string(),
                    "line_tax": line.line_tax.to_string(),
                    "tax_rate": f"{line.tax_rate_bp / 100:.2f}",
                }
                for line in result.lines
            ],
            "additionals": [
                {"description": item.description, "total": item.total.to_string(), "tax": item.tax.to_string()}
                for item in result.additionals
            ],
            "global_discount": {"type": "PERCENT", "value_bp": quote["global_discount_bp"]},
            "conditions": quote["conditions"],
            "notes": quote["notes"],
            "taxes": [],
            "totals": self._totals_view(result),
        }
        return payload

    def issue(self, context: TenantContext, quote_id: str, expected: int, valid_until: str | None) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        self._assert_version(quote, expected)
        assert_transition(quote["status"], EMITIDA)
        config = self._tenant_settings(context.tenant_id)
        valid_until = self._valid_until(context.tenant_id, valid_until or quote.get("valid_until"), config)
        result = self._recalculate_stored(context.tenant_id, quote_id)
        now_utc = datetime.now(timezone.utc)
        year = now_utc.year
        value = next_number(self.db, context.tenant_id, "QUOTE", year)
        number = f"{config['quote_prefix']}-{year}-{value:04d}"
        quote_for_snapshot = dict(quote)
        quote_for_snapshot["valid_until"] = valid_until
        snapshot = self._snapshot(context.tenant_id, quote_for_snapshot, result, number)
        payload_json = json.dumps(snapshot, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
        pdf_bytes = self.pdf_port.render(snapshot, config)
        snapshot_id = TokenService.uuid4()
        self.db.execute(
            models.quote_snapshots.insert().values(
                id=snapshot_id,
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                payload_json=payload_json,
                payload_sha256=sha256(payload_json.encode("utf-8")).hexdigest(),
                created_at=utc_now(),
            )
        )
        self.db.execute(
            models.quote_documents.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                quote_number=number,
                pdf_blob=pdf_bytes,
                pdf_sha256=sha256(pdf_bytes).hexdigest(),
                size_bytes=len(pdf_bytes),
                generated_at=utc_now(),
                template_version="v1",
                created_at=utc_now(),
            )
        )
        token = TokenService.opaque()
        expires_action = datetime.fromisoformat(valid_until.replace("Z", "+00:00"))
        expires_read = expires_action + timedelta(days=30)
        self.db.execute(
            models.public_tokens.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                token_hash=TokenService.sha256(token),
                token_prefix=token[:4],
                state="DISABLED",
                expires_at_read=expires_read.isoformat().replace("+00:00", "Z"),
                expires_at_action=valid_until,
                rotation_reason="ISSUE",
                created_at=utc_now(),
            )
        )
        self.db.execute(
            models.state_events.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                from_state=quote["status"],
                to_state=EMITIDA,
                actor_type="USER",
                actor_id=context.user_id,
                occurred_at=utc_now(),
                correlation_id=context.correlation_id,
                created_at=utc_now(),
            )
        )
        self.db.execute(
            update(models.quote_bases)
            .where(models.quote_bases.c.tenant_id == context.tenant_id, models.quote_bases.c.id == quote["base_id"])
            .values(base_number=value, year=year, current_version_id=quote_id, updated_at=utc_now())
        )
        self.db.execute(
            update(models.quote_versions)
            .where(models.quote_versions.c.tenant_id == context.tenant_id, models.quote_versions.c.id == quote_id)
            .values(
                status=EMITIDA,
                issue_date=datetime.now(BOGOTA).date().isoformat(),
                valid_until=valid_until,
                total_cents=result.totals.total.to_cents(),
                version=int(quote["version"]) + 1,
                updated_at=utc_now(),
                updated_by=context.user_id,
            )
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "QUOTE_ISSUED", "quote_version", quote_id, after={"quote_number": number}
        )
        self.db.commit()
        return self._view(self._quote(context.tenant_id, quote_id), result)

    def list(self, context: TenantContext, limit: int = 100) -> list[dict]:
        statement = select(models.quote_versions).where(
            models.quote_versions.c.tenant_id == context.tenant_id,
            models.quote_versions.c.deleted_at.is_(None),
        )
        if not context.is_admin:
            statement = statement.where(models.quote_versions.c.seller_id == context.user_id)
        rows = self.db.execute(statement.limit(min(limit, 100))).mappings().all()
        return [self._view(dict(row)) for row in rows]

    def get(self, context: TenantContext, quote_id: str) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        return self._view(quote)

    def pdf(self, context: TenantContext, quote_id: str) -> tuple[bytes, str]:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        row = self.db.execute(
            select(models.quote_documents).where(
                models.quote_documents.c.tenant_id == context.tenant_id,
                models.quote_documents.c.quote_version_id == quote_id,
            )
        ).mappings().first()
        if not row:
            raise NotFoundError("PDF no encontrado")
        return row["pdf_blob"], row["quote_number"]

    def history(self, context: TenantContext, quote_id: str) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        versions = self.db.execute(
            select(models.quote_versions).where(
                models.quote_versions.c.tenant_id == context.tenant_id,
                models.quote_versions.c.base_id == quote["base_id"],
            )
        ).mappings().all()
        events = self.db.execute(
            select(models.state_events).where(
                models.state_events.c.tenant_id == context.tenant_id,
                models.state_events.c.quote_version_id == quote_id,
            )
        ).mappings().all()
        return {
            "versions": [self._view(dict(row)) for row in versions],
            "events": [
                {"from": event["from_state"], "to": event["to_state"], "at": event["occurred_at"]}
                for event in events
            ],
        }

    def cancel(self, context: TenantContext, quote_id: str, reason: str) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        assert_transition(quote["status"], ANULADA)
        self.db.execute(
            update(models.public_tokens)
            .where(
                models.public_tokens.c.tenant_id == context.tenant_id,
                models.public_tokens.c.quote_version_id == quote_id,
                models.public_tokens.c.revoked_at.is_(None),
            )
            .values(revoked_at=utc_now(), state="REVOKED")
        )
        self.db.execute(
            update(models.quote_versions)
            .where(models.quote_versions.c.tenant_id == context.tenant_id, models.quote_versions.c.id == quote_id)
            .values(status=ANULADA, version=int(quote["version"]) + 1, updated_at=utc_now())
        )
        self.db.execute(
            models.state_events.insert().values(
                id=TokenService.uuid4(),
                tenant_id=context.tenant_id,
                quote_version_id=quote_id,
                from_state=quote["status"],
                to_state=ANULADA,
                actor_type="USER",
                actor_id=context.user_id,
                reason=reason,
                occurred_at=utc_now(),
                correlation_id=context.correlation_id,
                created_at=utc_now(),
            )
        )
        AuditService(AuditRepository(self.db), context.correlation_id).record(
            context, "QUOTE_CANCELLED", "quote_version", quote_id, after={"reason": reason}
        )
        self.db.commit()
        return self.get(context, quote_id)

    def duplicate(self, context: TenantContext, quote_id: str) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        result = self._recalculate_stored(context.tenant_id, quote_id)
        payload = QuotePayloadStub(
            type("Stub", (), {})(),
            quote,
            result,
        )
        return self.create(context, payload)

    def new_version(self, context: TenantContext, quote_id: str, reason: str) -> dict:
        quote = self._quote(context.tenant_id, quote_id)
        self._assert_owner(context, quote)
        if not can_create_new_version(quote["status"]):
            raise ConflictError("La versión actual no admite nueva versión")
        snapshot = self.db.execute(
            select(models.quote_snapshots.c.payload_json).where(
                models.quote_snapshots.c.tenant_id == context.tenant_id,
                models.quote_snapshots.c.quote_version_id == quote_id,
            )
        ).scalar_one_or_none()
        if not snapshot:
            raise NotFoundError("Snapshot no encontrado")
        payload_data = json.loads(snapshot)
        lines = [
            {
                "description": line["description"],
                "unit": line["unit"],
                "quantity": line["quantity"],
                "unit_price": {"amount": line["unit_price"], "currency": "COP"},
                "line_discount": None,
                "tax_rate": line["tax_rate"],
            }
            for line in payload_data["lines"]
        ]
        additionals = [
            {
                "description": item["description"],
                "amount": {"amount": item.get("total", "0.00"), "currency": "COP"},
                "taxable": False,
                "tax_rate": "0.00",
                "kind": "OTRO",
                "unit": "unidad",
            }
            for item in payload_data.get("additionals", [])
        ]
        stub = QuotePayloadStub(
            type("Stub", (), {})(),
            quote,
            None,
            customer_id=quote["customer_id"],
            seller_id=quote["seller_id"],
            lines=lines,
            additional_charges=additionals,
            conditions=quote["conditions"],
            notes=quote["notes"] or reason,
        )
        result = self.create(context, stub)
        self.db.execute(
            update(models.quote_versions)
            .where(models.quote_versions.c.tenant_id == context.tenant_id, models.quote_versions.c.id == result["id"])
            .values(version_number=int(quote["version_number"]) + 1, previous_version_id=quote_id)
        )
        self.db.commit()
        return self.get(context, result["id"])


class QuotePayloadStub:
    def __init__(self, original: Any, quote: Any, result: Any, **overrides: Any) -> None:
        overrides.pop("preserve_global", None)
        self.customer_id = overrides.get("customer_id", quote["customer_id"])
        self.seller_id = overrides.get("seller_id", quote["seller_id"])

        if "lines" in overrides:
            self.lines = as_obj(overrides["lines"])
        elif result is not None:
            self.lines = [
                SimpleNamespace(
                    catalog_item_id=line.catalog_item_id,
                    description=line.description,
                    unit=line.unit,
                    quantity=line.quantity,
                    unit_price=SimpleNamespace(amount=line.unit_price.to_string(), currency="COP"),
                    line_discount=SimpleNamespace(type=line.discount_type, value=line.discount_value),
                    tax_rate=f"{line.tax_rate_bp / 100:.2f}",
                )
                for line in result.lines
            ]
        else:
            self.lines = getattr(original, "lines", None) or []

        if "additional_charges" in overrides:
            self.additional_charges = as_obj(overrides["additional_charges"])
        elif result is not None:
            self.additional_charges = [
                SimpleNamespace(
                    kind=item.kind,
                    description=item.description,
                    unit=item.unit,
                    amount=SimpleNamespace(amount=item.amount.to_string(), currency="COP"),
                    taxable=item.taxable,
                    tax_rate=f"{item.tax_rate_bp / 100:.2f}",
                )
                for item in result.additionals
            ]
        else:
            self.additional_charges = getattr(original, "additional_charges", None) or []

        if "global_discount" in overrides:
            self.global_discount = as_obj(overrides["global_discount"])
        else:
            bp = int(quote["global_discount_bp"] or 0)
            self.global_discount = SimpleNamespace(type="PERCENT", value=f"{bp / 100:.2f}") if bp else None

        self.conditions = overrides.get("conditions", quote["conditions"])
        self.notes = overrides.get("notes", quote["notes"])
        self.valid_until = overrides.get("valid_until", quote["valid_until"])
