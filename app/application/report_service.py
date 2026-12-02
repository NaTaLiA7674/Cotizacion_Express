from sqlalchemy import and_, func, select
from sqlalchemy.orm import Session

from app.infrastructure.db import models


def _date_bound(value: str | None, *, end: bool = False) -> str | None:
    if not value:
        return None
    if len(value) == 10:
        return f"{value}T23:59:59.999999Z" if end else f"{value}T00:00:00Z"
    return value


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def quote_metrics(
        self,
        tenant_id: str,
        *,
        seller_id: str | None = None,
        date_from: str | None = None,
        date_to: str | None = None,
        customer_id: str | None = None,
        status: str | None = None,
        min_total: int | None = None,
        max_total: int | None = None,
        page: int = 1,
        page_size: int = 50,
    ) -> dict:
        conditions = [
            models.quote_versions.c.tenant_id == tenant_id,
            models.quote_versions.c.deleted_at.is_(None),
        ]
        if seller_id:
            conditions.append(models.quote_versions.c.seller_id == seller_id)
        if customer_id:
            conditions.append(models.quote_versions.c.customer_id == customer_id)
        if status:
            conditions.append(models.quote_versions.c.status == status)
        if date_from:
            conditions.append(models.quote_versions.c.created_at >= _date_bound(date_from))
        if date_to:
            conditions.append(models.quote_versions.c.created_at <= _date_bound(date_to, end=True))
        if min_total is not None:
            conditions.append(models.quote_versions.c.total_cents >= min_total)
        if max_total is not None:
            conditions.append(models.quote_versions.c.total_cents <= max_total)

        base_stmt = select(models.quote_versions).where(and_(*conditions))
        total_quotes = int(self.db.execute(select(func.count()).select_from(base_stmt.subquery())).scalar_one() or 0)

        page_size = max(1, min(page_size, 200))
        page = max(1, page)
        rows = self.db.execute(
            base_stmt.order_by(models.quote_versions.c.created_at.desc())
            .limit(page_size)
            .offset((page - 1) * page_size)
        ).mappings().all()

        by_status: dict[str, int] = {}
        for row in self.db.execute(
            select(models.quote_versions.c.status, func.count(models.quote_versions.c.id))
            .where(and_(*conditions))
            .group_by(models.quote_versions.c.status)
        ).all():
            by_status[row[0]] = int(row[1])

        total_cents = int(
            self.db.execute(
                select(func.coalesce(func.sum(models.quote_versions.c.total_cents), 0)).where(and_(*conditions))
            ).scalar_one()
            or 0
        )
        accepted = by_status.get("ACEPTADA", 0) + by_status.get("CONVERTIDA", 0)

        latest_rows = self.db.execute(
            select(models.quote_versions)
            .where(
                and_(
                    *conditions,
                    models.quote_versions.c.status.notin_(["REEMPLAZADA", "ANULADA"]),
                )
            )
            .order_by(models.quote_versions.c.base_id, models.quote_versions.c.version_number.desc())
        ).mappings().all()
        seen = set()
        active_total = 0
        for row in latest_rows:
            if row["base_id"] in seen:
                continue
            seen.add(row["base_id"])
            active_total += int(row["total_cents"] or 0)

        orders_total = int(
            self.db.execute(
                select(func.count(models.orders.c.id)).where(
                    models.orders.c.tenant_id == tenant_id,
                    models.orders.c.deleted_at.is_(None),
                )
            ).scalar_one()
            or 0
        )

        return {
            "quotes_by_status": by_status,
            "quotes_total": total_quotes,
            "average_amount": {"amount": f"{(total_cents / max(total_quotes, 1)) / 100:.2f}", "currency": "COP"},
            "conversion_rate": f"{accepted / total_quotes:.4f}" if total_quotes else "0",
            "active_quotes_total_cents": active_total,
            "orders_total": orders_total,
            "items": [
                {
                    "id": row["id"],
                    "base_id": row["base_id"],
                    "status": row["status"],
                    "customer_id": row["customer_id"],
                    "seller_id": row["seller_id"],
                    "total_cents": row["total_cents"],
                    "created_at": row["created_at"],
                }
                for row in rows
            ],
            "page": page,
            "page_size": page_size,
        }
