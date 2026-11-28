from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.infrastructure.db import models


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db

    def quote_metrics(self, tenant_id: str) -> dict:
        rows = self.db.execute(
            select(models.quote_versions.c.status, func.count(models.quote_versions.c.id)).where(
                models.quote_versions.c.tenant_id == tenant_id
            ).group_by(models.quote_versions.c.status)
        ).all()
        orders = self.db.execute(
            select(func.count(models.orders.c.id)).where(models.orders.c.tenant_id == tenant_id)
        ).scalar_one()
        by_status = {status: int(count) for status, count in rows}
        return {
            "quotes_by_status": by_status,
            "quotes_total": sum(by_status.values()),
            "orders_total": int(orders),
        }
