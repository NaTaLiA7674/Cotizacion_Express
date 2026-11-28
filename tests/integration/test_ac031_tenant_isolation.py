from uuid import uuid4

from app.infrastructure.db import models
from app.infrastructure.db.repositories import all_tenant_tables, scoped_repository


def test_ac031_cross_tenant_get_returns_none(db_session, two_tenants):
    tenant_a, tenant_b = two_tenants
    entity_id = str(uuid4())
    db_session.execute(
        models.customers.insert().values(
            id=entity_id,
            tenant_id=tenant_a,
            nombre="Cliente A",
            created_at="2026-11-27T00:00:00Z",
            updated_at="2026-11-27T00:00:00Z",
        )
    )
    db_session.commit()

    for name in all_tenant_tables():
        repository = scoped_repository(db_session, name)
        assert repository.get(tenant_a, entity_id) is None or name == "customers"
        assert repository.get(tenant_b, entity_id) is None
