import binascii
from types import SimpleNamespace
from uuid import uuid4

import pytest
from sqlalchemy import select

from app.application.quote_service import QuoteService
from app.application.tenant_context import TenantContext
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.session import utc_now
from app.infrastructure.pdf.reportlab_renderer import reportlab_renderer
from app.infrastructure.security.password_hasher import PasswordHasher


class FailingPdf:
    def render(self, snapshot, settings):
        raise RuntimeError("boom")


def test_pdf_renderer_does_not_silently_ignore_corrupt_logo():
    with pytest.raises(binascii.Error):
        reportlab_renderer.render({}, {"logo_blob": "%%%not-base64%%%"})


def _seed(db_session):
    tenant_id = str(uuid4())
    user_id = str(uuid4())
    customer_id = str(uuid4())
    now = utc_now()
    db_session.execute(models.tenants.insert().values(id=tenant_id, razon_social="T", nit="1", email_contacto="a@a.test", activo=1, created_at=now, updated_at=now))
    db_session.execute(models.tenant_settings.insert().values(tenant_id=tenant_id))
    db_session.execute(models.users.insert().values(id=user_id, tenant_id=tenant_id, email="u@test.test", password_hash=PasswordHasher().hash("x"), full_name="U", role="SELLER", state="ACTIVE", created_at=now, updated_at=now))
    db_session.execute(models.customers.insert().values(id=customer_id, tenant_id=tenant_id, nombre="C", created_at=now, updated_at=now, updated_by=user_id))
    db_session.commit()
    return tenant_id, user_id, customer_id


def _payload(customer_id, seller_id):
    return SimpleNamespace(
        customer_id=customer_id,
        seller_id=seller_id,
        lines=[SimpleNamespace(description="S", unit="u", quantity=1, unit_price=SimpleNamespace(amount="100.00", currency="COP"), line_discount=None, tax_rate="0.00", catalog_item_id=None)],
        additional_charges=[],
        global_discount=None,
        conditions="c",
        notes="n",
        valid_until="2026-12-15",
    )


def test_ac052_pdf_failure_does_not_consume_number(db_session):
    tenant_id, user_id, customer_id = _seed(db_session)
    context = TenantContext(tenant_id, user_id, "SELLER", "corr")
    service = QuoteService(db_session, SimpleNamespace(public_base_url="http://testserver"), pdf=FailingPdf())
    quote = service.create(context, _payload(customer_id, user_id))

    try:
        service.issue(context, quote["id"], 1, None)
    except RuntimeError:
        pass
    else:
        raise AssertionError("expected failure")

    db_session.rollback()
    refreshed = db_session.execute(select(models.quote_versions).where(models.quote_versions.c.id == quote["id"])).mappings().first()
    seq = db_session.execute(select(models.numbering_sequences).where(models.numbering_sequences.c.tenant_id == tenant_id)).mappings().first()
    assert refreshed["status"] == "BORRADOR"
    assert refreshed["issue_date"] is None
    assert seq is None or int(seq["next_value"]) == 1