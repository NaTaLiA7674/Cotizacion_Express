from collections.abc import Iterable

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.domain.ports import AuditEvent
from app.domain.token import TokenService
from app.infrastructure.db import models


class ScopedRepository:
    def __init__(self, db: Session, table) -> None:
        self.db = db
        self.table = table

    def _id_column(self):
        return self.table.c.id if "id" in self.table.c else self.table.c.customer_id

    def get(self, tenant_id: str, entity_id: str):
        statement = select(self.table).where(
            self.table.c.tenant_id == tenant_id,
            self._id_column() == entity_id,
        )
        return self.db.execute(statement).mappings().first()

    def list(self, tenant_id: str, filters: dict | None = None, limit: int = 100):
        statement = select(self.table).where(self.table.c.tenant_id == tenant_id)
        for field, value in (filters or {}).items():
            statement = statement.where(self.table.c[field] == value)
        statement = statement.limit(min(limit, 100))
        return self.db.execute(statement).mappings().all()

    def create(self, tenant_id: str, values: dict):
        payload = dict(values)
        payload["tenant_id"] = tenant_id
        result = self.db.execute(self.table.insert().values(**payload))
        return self.get(tenant_id, result.inserted_primary_key[0])

    def update(self, tenant_id: str, entity_id: str, values: dict):
        statement = (
            update(self.table)
            .where(self.table.c.tenant_id == tenant_id, self._id_column() == entity_id)
            .values(**values)
        )
        result = self.db.execute(statement)
        if result.rowcount == 0:
            return None
        return self.get(tenant_id, entity_id)


class AuditRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def record(self, event: AuditEvent) -> None:
        self.db.execute(
            models.audit_logs.insert().values(
                id=TokenService.uuid4(),
                tenant_id=event.tenant_id,
                actor_id=event.actor_id,
                actor_type=event.actor_type,
                action=event.action,
                entity_type=event.entity_type,
                entity_id=event.entity_id,
                before_json=event.before_json,
                after_json=event.after_json,
                correlation_id=event.correlation_id,
                occurred_at=event.occurred_at,
            )
        )


def scoped_repository(db: Session, name: str) -> ScopedRepository:
    tables: dict[str, object] = {
        "customers": models.customers,
        "categories": models.categories,
        "catalog_items": models.catalog_items,
        "taxes": models.taxes,
        "quote_bases": models.quote_bases,
        "quote_versions": models.quote_versions,
        "quote_snapshots": models.quote_snapshots,
        "quote_lines": models.quote_lines,
        "quote_additionals": models.quote_additionals,
        "quote_documents": models.quote_documents,
        "public_tokens": models.public_tokens,
        "sharing_records": models.sharing_records,
        "responses": models.responses,
        "state_events": models.state_events,
        "orders": models.orders,
        "order_events": models.order_events,
        "telegram_customer_links": models.telegram_customer_links,
        "telegram_deliveries": models.telegram_deliveries,
    }
    return ScopedRepository(db, tables[name])


def all_tenant_tables() -> Iterable[str]:
    return (
        "customers",
        "categories",
        "catalog_items",
        "taxes",
        "quote_bases",
        "quote_versions",
        "quote_snapshots",
        "quote_lines",
        "quote_additionals",
        "quote_documents",
        "public_tokens",
        "sharing_records",
        "responses",
        "state_events",
        "orders",
        "order_events",
        "telegram_customer_links",
        "telegram_deliveries",
    )
