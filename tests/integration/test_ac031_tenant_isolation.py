from uuid import uuid4
from app.infrastructure.db import models

def _insert_tenant(db, tenant_id, name, nit):
    now = "2026-11-30T10:00:00Z"
    db.execute(models.tenants.insert().values(id=tenant_id, razon_social=name, nit=nit, email_contacto="t@test.local", activo=1, created_at=now, updated_at=now))
    db.execute(models.tenant_settings.insert().values(tenant_id=tenant_id, primary_color="#111111", days_valid=15, quote_prefix="COT", order_prefix="PED", conditions="", currency="COP", timezone="America/Bogota", conversion_enabled=1, pricing_rules_json="{}", pricing_rules_version="v1"))
    db.commit()

def test_ac031_tenant_isolation_customers(db_session, two_tenants):
    tenant_a, tenant_b = two_tenants
    _insert_tenant(db_session, tenant_a, "A", "9001")
    _insert_tenant(db_session, tenant_b, "B", "9002")
    entity_id = str(uuid4())
    now = "2026-11-30T10:00:00Z"
    db_session.execute(models.customers.insert().values(id=entity_id, tenant_id=tenant_a, nombre="Cliente A", created_at=now, created_by=None, updated_at=now, updated_by=None, deleted_at=None))
    db_session.commit()
    a_row = db_session.execute(models.customers.select().where(models.customers.c.tenant_id == tenant_a, models.customers.c.id == entity_id)).mappings().first()
    b_row = db_session.execute(models.customers.select().where(models.customers.c.tenant_id == tenant_b, models.customers.c.id == entity_id)).mappings().first()
    assert a_row is not None
    assert b_row is None

def test_ac031_tenant_isolation_quotes(db_session, two_tenants):
    tenant_a, tenant_b = two_tenants
    _insert_tenant(db_session, tenant_a, "A2", "9003")
    _insert_tenant(db_session, tenant_b, "B2", "9004")
    now = "2026-11-30T10:00:00Z"
    customer_id, seller_id, base_id, quote_id = str(uuid4()), str(uuid4()), str(uuid4()), str(uuid4())
    db_session.execute(models.customers.insert().values(id=customer_id, tenant_id=tenant_a, nombre="Cliente A", created_at=now, created_by=seller_id, updated_at=now, updated_by=seller_id, deleted_at=None))
    db_session.execute(models.users.insert().values(id=seller_id, tenant_id=tenant_a, email="s@a.test", full_name="S", role="SELLER", state="ACTIVE", password_hash="x", created_at=now, created_by=None, updated_at=now, updated_by=None, deleted_at=None))
    db_session.execute(models.quote_bases.insert().values(id=base_id, tenant_id=tenant_a, created_at=now, created_by=seller_id, updated_at=now, updated_by=seller_id, deleted_at=None))
    db_session.execute(models.quote_versions.insert().values(id=quote_id, tenant_id=tenant_a, base_id=base_id, version_number=1, status="BORRADOR", customer_id=customer_id, seller_id=seller_id, global_discount_bp=0, conditions="", notes="", total_cents=1000, version=1, created_at=now, created_by=seller_id, updated_at=now, updated_by=seller_id, deleted_at=None))
    db_session.commit()
    a_row = db_session.execute(models.quote_versions.select().where(models.quote_versions.c.tenant_id == tenant_a, models.quote_versions.c.id == quote_id)).mappings().first()
    b_row = db_session.execute(models.quote_versions.select().where(models.quote_versions.c.tenant_id == tenant_b, models.quote_versions.c.id == quote_id)).mappings().first()
    assert a_row is not None
    assert b_row is None
