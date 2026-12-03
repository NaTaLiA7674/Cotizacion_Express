import base64
import re
import time
import zlib
from io import BytesIO
from uuid import uuid4

from PIL import Image
from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.deps import get_db
from app.application.telegram_service import TelegramService
from app.domain.token import TokenService
from app.infrastructure.db import models
from app.infrastructure.db.session import utc_now
from app.infrastructure.security.password_hasher import PasswordHasher
from app.infrastructure.telegram.fake_telegram import FakeTelegram
from app.main import create_app
from app.settings import Settings


def _settings() -> Settings:
    return Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="http://testserver",
        db_path="var/test_cotizacion_express.db",
    )


def _telegram_settings() -> Settings:
    return Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="http://testserver",
        db_path="var/test_cotizacion_express.db",
        telegram_enabled=True,
        telegram_mode="polling",
        telegram_bot_token="test-token",
        telegram_bot_username="test_bot",
    )


def _pdf_text(content: bytes) -> str:
    stream = re.search(rb"stream\n(.*?)endstream", content, re.S)
    if not stream:
        return content.decode("latin-1")
    try:
        return zlib.decompress(base64.a85decode(stream.group(1).strip(), adobe=True)).decode("latin-1")
    except Exception:
        return content.decode("latin-1")


def _seed(db_session):
    tenant_id = str(uuid4())
    user_id = str(uuid4())
    now = utc_now()
    db_session.execute(
        models.tenants.insert().values(
            id=tenant_id,
            razon_social="Pruebas S.A.S.",
            nit="900000001",
            email_contacto="admin@pruebas.test",
            activo=1,
            created_at=now,
            updated_at=now,
        )
    )
    db_session.execute(
        models.tenant_settings.insert().values(tenant_id=tenant_id)
    )
    db_session.execute(
        models.users.insert().values(
            id=user_id,
            tenant_id=tenant_id,
            email="admin@pruebas.test",
            password_hash=PasswordHasher().hash("Cambiar1234!"),
            full_name="Admin Pruebas",
            role="BUSINESS_ADMIN",
            state="ACTIVE",
            created_at=now,
            updated_at=now,
        )
    )
    db_session.commit()
    return tenant_id, user_id


def _client(db_session):
    _seed(db_session)
    app = create_app(_settings())
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = FakeTelegram()
    client = TestClient(app)
    response = client.post("/api/v1/auth/login", json={"email": "admin@pruebas.test", "password": "Cambiar1234!"})
    assert response.status_code == 200, response.text
    csrf = response.json()["csrf_token"]
    return client, {"X-CSRF-Token": csrf}


def _create_seller_client(admin, admin_headers, email="vendedora@pruebas.test"):
    created = admin.post(
        "/api/v1/users",
        headers={**admin_headers, "Idempotency-Key": str(uuid4())},
        json={
            "full_name": "Vendedora Prueba",
            "email": email,
            "password": "Vendedora123!",
            "role": "SELLER",
        },
    )
    assert created.status_code == 201, created.text
    seller_client = TestClient(admin.app)
    login = seller_client.post(
        "/api/v1/auth/login",
        json={"email": email, "password": "Vendedora123!"},
    )
    assert login.status_code == 200, login.text
    return seller_client, {"X-CSRF-Token": login.json()["csrf_token"]}, created.json()["id"]


def test_tenant_settings_saves_logo_and_audits_only_metadata(db_session):
    client, headers = _client(db_session)
    image = BytesIO()
    Image.new("RGB", (1, 1), color=(12, 34, 56)).save(image, format="PNG")
    logo_bytes = image.getvalue()

    response = client.patch(
        "/api/v1/tenant/settings",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"logo": base64.b64encode(logo_bytes).decode("ascii")},
    )

    assert response.status_code == 200, response.text
    assert response.json()["logo_mime"] == "image/png"
    saved_mime = db_session.execute(
        select(models.tenant_settings.c.logo_mime).where(models.tenant_settings.c.logo_blob == logo_bytes)
    ).scalar_one()
    assert saved_mime == "image/png"
    audit_json = db_session.execute(
        select(models.audit_logs.c.after_json).where(
            models.audit_logs.c.action == "TENANT_SETTINGS_UPDATED",
            models.audit_logs.c.after_json.like('%"logo_mime": "image/png"%'),
        )
    ).scalar_one()
    assert "logo_blob" not in audit_json


def test_tenant_admin_gets_one_time_password_and_must_change_it(db_session):
    platform_user_id = str(uuid4())
    db_session.execute(
        models.users.insert().values(
            id=platform_user_id,
            tenant_id=None,
            email="platform@pruebas.test",
            password_hash=PasswordHasher().hash("PlatformPass123!"),
            full_name="Platform Admin",
            role="PLATFORM_ADMIN",
            state="ACTIVE",
        )
    )
    db_session.commit()
    app = create_app(_settings())
    app.dependency_overrides[get_db] = lambda: db_session
    platform = TestClient(app)
    login = platform.post(
        "/api/v1/auth/login",
        json={"email": "platform@pruebas.test", "password": "PlatformPass123!"},
    )
    assert login.status_code == 200
    assert login.json()["must_change_password"] is False
    headers = {"X-CSRF-Token": login.json()["csrf_token"], "Idempotency-Key": "tenant-create-once"}
    body = {
        "razon_social": "Negocio nuevo",
        "nit": "900123456",
        "email_contacto": "contacto@negocio.test",
        "admin": {"full_name": "Admin Nuevo", "email": "admin@negocio.test"},
    }

    created = platform.post("/api/v1/platform/tenants", headers=headers, json=body)
    assert created.status_code == 201, created.text
    initial_password = created.json()["initial_password"]
    assert initial_password
    assert initial_password != "Cambiar1234!"
    admin = db_session.execute(
        models.users.select().where(models.users.c.id == created.json()["admin_user_id"])
    ).mappings().one()
    assert admin["must_change_password"] == 1
    assert PasswordHasher().verify(admin["password_hash"], initial_password)

    replay = platform.post("/api/v1/platform/tenants", headers=headers, json=body)
    assert replay.status_code == 201
    assert replay.json()["initial_password"] is None
    cached = db_session.execute(
        models.idempotency_records.select().where(models.idempotency_records.c.endpoint == "API-006")
    ).mappings().one()
    assert initial_password not in cached["response_json"]

    admin_client = TestClient(app)
    admin_login = admin_client.post(
        "/api/v1/auth/login",
        json={"email": "admin@negocio.test", "password": initial_password},
    )
    assert admin_login.status_code == 200
    assert admin_login.json()["must_change_password"] is True
    assert admin_client.get("/api/v1/tenant/settings").status_code == 403
    changed = admin_client.post(
        "/api/v1/auth/password/change",
        headers={"X-CSRF-Token": admin_login.json()["csrf_token"]},
        json={"current_password": initial_password, "new_password": "NewAdminPass123!"},
    )
    assert changed.status_code == 204
    assert admin_client.get("/api/v1/auth/session").json()["must_change_password"] is False
    assert admin_client.get("/api/v1/tenant/settings").status_code == 200


def _seller_client(db_session):
    admin, admin_headers = _client(db_session)
    seller_client, seller_headers, _ = _create_seller_client(admin, admin_headers)
    return seller_client, seller_headers


def test_only_sellers_can_register_customers_and_create_quotes(db_session):
    admin, admin_headers = _client(db_session)
    admin_customer = admin.post(
        "/api/v1/customers",
        headers={**admin_headers, "Idempotency-Key": str(uuid4())},
        json={"nombre": "No debe crearse desde administración"},
    )
    assert admin_customer.status_code == 403

    second_admin = admin.post(
        "/api/v1/users",
        headers={**admin_headers, "Idempotency-Key": str(uuid4())},
        json={
            "full_name": "Segundo administrador",
            "email": "segundo-admin@pruebas.test",
            "password": "AdminPruebas123!",
            "role": "BUSINESS_ADMIN",
        },
    )
    assert second_admin.status_code == 201, second_admin.text

    seller_client, seller_headers, seller_id = _create_seller_client(admin, admin_headers)

    customer = seller_client.post(
        "/api/v1/customers",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={"nombre": "Cliente de la vendedora"},
    )
    assert customer.status_code == 201, customer.text
    quote_body = {
        "customer_id": customer.json()["id"],
        "seller_id": seller_id,
        "lines": [
            {
                "description": "Servicio",
                "quantity": 1,
                "unit_price": {"amount": "100.00", "currency": "COP"},
                "tax_rate": "0.00",
            }
        ],
        "additional_charges": [],
        "conditions": "",
    }

    denied_quote = admin.post(
        "/api/v1/quotes",
        headers={**admin_headers, "Idempotency-Key": str(uuid4())},
        json=quote_body,
    )
    denied_preview = admin.post("/api/v1/quotes/preview", headers=admin_headers, json=quote_body)
    assert denied_quote.status_code == denied_preview.status_code == 403

    seller_settings = seller_client.patch(
        "/api/v1/tenant/settings",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={"discount_presets": ["5"]},
    )
    invalid_presets = admin.patch(
        "/api/v1/tenant/settings",
        headers={**admin_headers, "Idempotency-Key": str(uuid4())},
        json={"discount_presets": ["101"]},
    )
    assert seller_settings.status_code == 403
    assert invalid_presets.status_code == 422

    configured_discounts = admin.patch(
        "/api/v1/tenant/settings",
        headers={**admin_headers, "Idempotency-Key": str(uuid4())},
        json={"discount_presets": ["5", "10"]},
    )
    assert configured_discounts.status_code == 200, configured_discounts.text
    assert configured_discounts.json()["discount_presets"] == ["5.00", "10.00"]

    unconfigured_discount = seller_client.post(
        "/api/v1/quotes",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={**quote_body, "global_discount": {"type": "PERCENT", "value": "7.00"}},
    )
    unconfigured_line_discount = seller_client.post(
        "/api/v1/quotes",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={
            **quote_body,
            "lines": [
                {
                    **quote_body["lines"][0],
                    "line_discount": {"type": "PERCENT", "value": "7.00"},
                }
            ],
        },
    )
    fixed_discount = seller_client.post(
        "/api/v1/quotes",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={
            **quote_body,
            "lines": [
                {
                    **quote_body["lines"][0],
                    "line_discount": {"type": "AMOUNT", "value": "1.00"},
                }
            ],
        },
    )
    unconfigured_preview = seller_client.post(
        "/api/v1/quotes/preview",
        headers=seller_headers,
        json={**quote_body, "global_discount": {"type": "PERCENT", "value": "7.00"}},
    )
    assert (
        unconfigured_discount.status_code
        == unconfigured_line_discount.status_code
        == unconfigured_preview.status_code
        == 400
    )
    assert fixed_discount.status_code == 422

    preview = seller_client.post("/api/v1/quotes/preview", headers=seller_headers, json=quote_body)
    allowed_discount = seller_client.post(
        "/api/v1/quotes",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={
            **quote_body,
            "lines": [
                {
                    **quote_body["lines"][0],
                    "line_discount": {"type": "PERCENT", "value": "5.00"},
                }
            ],
            "global_discount": {"type": "PERCENT", "value": "10.00"},
        },
    )
    quote = seller_client.post(
        "/api/v1/quotes",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json=quote_body,
    )
    assert preview.status_code == 200, preview.text
    assert allowed_discount.status_code == 201, allowed_discount.text
    assert quote.status_code == 201, quote.text
    assert quote.json()["id"] in [item["id"] for item in admin.get("/api/v1/quotes").json()["items"]]
    duplicate = admin.post(
        f"/api/v1/quotes/{quote.json()['id']}/duplicate",
        headers={**admin_headers, "Idempotency-Key": str(uuid4())},
        json={},
    )
    assert duplicate.status_code == 403


def test_quote_lifecycle(db_session):
    admin, admin_headers = _client(db_session)
    configured_discounts = admin.patch(
        "/api/v1/tenant/settings",
        headers={**admin_headers, "Idempotency-Key": str(uuid4())},
        json={"discount_presets": ["10.00"]},
    )
    assert configured_discounts.status_code == 200, configured_discounts.text
    client, headers, _ = _create_seller_client(admin, admin_headers)

    customer = client.post(
        "/api/v1/customers",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"nombre": "Cliente Uno", "nit": "800123456"},
    )
    assert customer.status_code == 201, customer.text
    customer_id = customer.json()["id"]

    quote = client.post(
        "/api/v1/quotes",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "customer_id": customer_id,
            "seller_id": client.get("/api/v1/auth/session").json()["user_id"],
            "lines": [
                {
                    "description": "Servicio",
                    "unit": "unidad",
                    "quantity": 2,
                    "unit_price": {"amount": "100.00", "currency": "COP"},
                    "tax_rate": "19.00",
                }
            ],
            "additional_charges": [],
            "conditions": "Pago contado",
            "valid_until": "2026-12-15",
        },
    )
    assert quote.status_code == 201, quote.text
    quote_id = quote.json()["id"]
    assert quote.json()["quote_number"] is None
    assert quote.json()["valid_until"].startswith("2026-12-15")
    assert len(quote.json()["lines"]) == 1
    assert quote.json()["lines"][0]["description"] == "Servicio"
    assert quote.json()["totals"]["total"]["amount"] == "238.00"

    patched = client.patch(
        f"/api/v1/quotes/{quote_id}",
        headers={**headers, "Idempotency-Key": str(uuid4()), "If-Match": "1"},
        json={
            "conditions": "Pago 30 días",
            "notes": "Nota interna",
            "global_discount": {"type": "PERCENT", "value": "10.00"},
            "lines": [
                {
                    "description": "Servicio ajustado",
                    "unit": "unidad",
                    "quantity": 1,
                    "unit_price": {"amount": "100.00", "currency": "COP"},
                    "tax_rate": "19.00",
                }
            ],
        },
    )
    assert patched.status_code == 200, patched.text
    assert patched.json()["conditions"] == "Pago 30 días"
    assert patched.json()["notes"] == "Nota interna"
    assert patched.json()["lines"][0]["description"] == "Servicio ajustado"
    assert patched.json()["totals"]["total"]["amount"] == "107.10"
    assert patched.json()["version"] == 2

    detail = client.get(f"/api/v1/quotes/{quote_id}")
    assert detail.status_code == 200, detail.text
    assert detail.json()["created_at"]
    assert detail.json()["lines"][0]["line_total"]["amount"] == "107.10"

    issued = client.post(
        f"/api/v1/quotes/{quote_id}/issue",
        headers={**headers, "Idempotency-Key": str(uuid4()), "If-Match": "2"},
        json={},
    )
    assert issued.status_code == 200, issued.text
    assert issued.json()["quote_number"].startswith("COT-")
    assert issued.json()["version"] == 3

    pdf = client.get(f"/api/v1/quotes/{quote_id}/pdf")
    assert pdf.status_code == 200, pdf.text
    assert pdf.content.startswith(b"%PDF")
    pdf_text = _pdf_text(pdf.content)
    assert "TOTAL $ 107,10 COP" in pdf_text
    assert "Vigencia: 15/12/2026" in pdf_text, pdf_text
    assert "{'amount'" not in pdf_text
    assert "None" not in pdf_text

    link = client.post(
        f"/api/v1/quotes/{quote_id}/public-link",
        headers=headers,
        json={"reason": "USER_REQUEST"},
    )
    assert link.status_code == 200, link.text
    assert link.json()["public_url"].startswith("http://testserver/c/")
    first_token = link.json()["public_url"].rsplit("/", 1)[-1]

    relink = client.post(
        f"/api/v1/quotes/{quote_id}/public-link",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"reason": "USER_REQUEST"},
    )
    assert relink.status_code == 200, relink.text
    token = relink.json()["public_url"].rsplit("/", 1)[-1]
    assert token != first_token

    shared = client.post(
        f"/api/v1/quotes/{quote_id}/share",
        headers={**headers, "Idempotency-Key": str(uuid4()), "If-Match": "3"},
        json={"channel": "MANUAL", "recipient": "cliente@test.com"},
    )
    assert shared.status_code == 200, shared.text
    assert shared.json()["status"] == "ENVIADA"
    assert shared.json()["replacement_skipped_reason"] is None

    new_version = client.post(
        f"/api/v1/quotes/{quote_id}/new-version",
        headers={**headers, "Idempotency-Key": str(uuid4()), "If-Match": "3"},
        json={"reason": "Ajuste de prueba"},
    )
    assert new_version.status_code == 201, new_version.text
    version_id = new_version.json()["id"]

    viewed = client.get(f"/public/v1/quotes/{token}")
    assert viewed.status_code == 200, viewed.text
    assert viewed.json()["can_respond"] is True

    responded = client.post(
        f"/public/v1/quotes/{token}/response",
        headers={"Idempotency-Key": str(uuid4())},
        json={"type": "ACEPTAR"},
    )
    assert responded.status_code == 200, responded.text
    assert responded.json()["status"] == "ACEPTADA"

    converted = client.post(
        f"/api/v1/quotes/{quote_id}/convert-to-order",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={},
    )
    assert converted.status_code == 200, converted.text
    assert converted.json()["quote_version_id"] == quote_id
    orders = client.get("/api/v1/orders")
    assert orders.status_code == 200, orders.text
    order = next((row for row in orders.json() if row["quote_version_id"] == quote_id), None)
    assert order is not None
    assert order["customer_name"] == "Cliente Uno"
    assert order["created_at"]

    issued_v2 = client.post(
        f"/api/v1/quotes/{version_id}/issue",
        headers={
            **headers,
            "Idempotency-Key": str(uuid4()),
            "If-Match": str(new_version.json()["version"]),
        },
        json={},
    )
    assert issued_v2.status_code == 200, issued_v2.text

    link_v2 = client.post(
        f"/api/v1/quotes/{version_id}/public-link",
        headers=headers,
        json={"reason": "USER_REQUEST"},
    )
    assert link_v2.status_code == 200, link_v2.text

    shared_v2 = client.post(
        f"/api/v1/quotes/{version_id}/share",
        headers={
            **headers,
            "Idempotency-Key": str(uuid4()),
            "If-Match": str(issued_v2.json()["version"]),
        },
        json={"channel": "MANUAL", "recipient": "cliente@test.com"},
    )
    assert shared_v2.status_code == 200, shared_v2.text
    assert shared_v2.json()["replacement_skipped_reason"] == "PREVIOUS_ACCEPTED"
    assert shared_v2.json()["replaced_version_id"] is None

    reason = db_session.execute(
        select(models.sharing_records.c.replacement_skipped_reason).where(
            models.sharing_records.c.quote_version_id == version_id
        )
    ).scalar_one()
    assert reason == "PREVIOUS_ACCEPTED"

    history = client.get(f"/api/v1/quotes/{quote_id}/history")
    assert history.status_code == 200, history.text
    assert history.json()["versions"][0]["created_at"]
    assert all(event["at"] for event in history.json()["events"])
    assert any(event["to"] == "ACEPTADA" for event in history.json()["events"])


def test_idempotency_replay(db_session):
    client, headers = _seller_client(db_session)
    key = str(uuid4())
    body = {"nombre": "Cliente Idempotente", "nit": "800999888"}
    first = client.post("/api/v1/customers", headers={**headers, "Idempotency-Key": key}, json=body)
    second = client.post("/api/v1/customers", headers={**headers, "Idempotency-Key": key}, json=body)
    assert first.status_code == second.status_code == 201
    assert first.json()["id"] == second.json()["id"]


def test_catalog_lists(db_session):
    client, headers = _client(db_session)

    category = client.post(
        "/api/v1/categories",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"name": "Servicios", "position": 1},
    )
    assert category.status_code == 201, category.text

    tax = client.post(
        "/api/v1/taxes",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"name": "IVA", "rate": "19.00", "active": True},
    )
    assert tax.status_code == 201, tax.text

    categories = client.get("/api/v1/categories")
    assert categories.status_code == 200, categories.text
    assert any(item["name"] == "Servicios" for item in categories.json())

    taxes = client.get("/api/v1/taxes")
    assert taxes.status_code == 200, taxes.text
    assert any(item["name"] == "IVA" for item in taxes.json())


def test_quote_uses_catalog_tax_and_preview_matches_discounted_totals(db_session):
    client, headers = _client(db_session)
    seller_client, seller_headers, seller_id = _create_seller_client(client, headers)
    configured_discounts = client.patch(
        "/api/v1/tenant/settings",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"discount_presets": ["10.00"]},
    )
    assert configured_discounts.status_code == 200, configured_discounts.text
    customer = seller_client.post(
        "/api/v1/customers",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={"nombre": "Cliente Impuestos"},
    )
    assert customer.status_code == 201, customer.text

    tax = client.post(
        "/api/v1/taxes",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"name": "IVA", "rate": "19.00", "active": True},
    )
    assert tax.status_code == 201, tax.text
    item = client.post(
        "/api/v1/catalog-items",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "sku": "SVC-IVA",
            "name": "Servicio gravado",
            "description": "Servicio con IVA predeterminado",
            "category_id": None,
            "unit": "unidad",
            "unit_price": "100.00",
            "default_tax_id": tax.json()["id"],
            "active": True,
        },
    )
    assert item.status_code == 201, item.text

    quote_body = {
        "customer_id": customer.json()["id"],
        "seller_id": seller_id,
        "lines": [
            {
                "catalog_item_id": item.json()["id"],
                "description": "Servicio gravado",
                "unit": "unidad",
                "quantity": 1,
                "unit_price": {"amount": "100.00", "currency": "COP"},
            }
        ],
        "additional_charges": [],
        "conditions": "",
    }
    default_tax_quote = seller_client.post(
        "/api/v1/quotes",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json=quote_body,
    )
    assert default_tax_quote.status_code == 201, default_tax_quote.text
    assert default_tax_quote.json()["lines"][0]["tax_rate"] == "19.00"
    assert default_tax_quote.json()["totals"]["total"]["amount"] == "119.00"

    zero_tax_body = {
        **quote_body,
        "lines": [{**quote_body["lines"][0], "tax_rate": "0.00"}],
    }
    zero_tax_quote = seller_client.post(
        "/api/v1/quotes",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json=zero_tax_body,
    )
    assert zero_tax_quote.status_code == 201, zero_tax_quote.text
    assert zero_tax_quote.json()["lines"][0]["tax_rate"] == "0.00"
    assert zero_tax_quote.json()["totals"]["total"]["amount"] == "100.00"

    report = client.get(
        "/api/v1/reports/quote-metrics",
        params={
            "from_date": default_tax_quote.json()["created_at"][:10],
            "to_date": default_tax_quote.json()["created_at"][:10],
            "customer_id": customer.json()["id"],
            "seller_id": seller_id,
            "status": "BORRADOR",
            "min_total": 11900,
            "max_total": 11900,
        },
    )
    assert report.status_code == 200, report.text
    assert report.json()["quotes_total"] == 1
    assert report.json()["items"][0]["id"] == default_tax_quote.json()["id"]

    quotes_before_preview = len(client.get("/api/v1/quotes").json()["items"])
    preview = seller_client.post(
        "/api/v1/quotes/preview",
        headers=seller_headers,
        json={
            **quote_body,
            "global_discount": {"type": "PERCENT", "value": "10.00"},
            "additional_charges": [
                {
                    "description": "Transporte",
                    "amount": {"amount": "20.00", "currency": "COP"},
                    "taxable": True,
                    "tax_rate": "19.00",
                }
            ],
        },
    )
    assert preview.status_code == 200, preview.text
    assert preview.json()["totals"]["global_discount"]["amount"] == "10.00"
    assert preview.json()["totals"]["taxes"]["amount"] == "20.90"
    assert preview.json()["totals"]["total"]["amount"] == "130.90"
    assert len(client.get("/api/v1/quotes").json()["items"]) == quotes_before_preview


def test_order_conversion_rejects_invalid_state_and_duplicate(db_session):
    client, headers = _seller_client(db_session)
    customer = client.post(
        "/api/v1/customers",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"nombre": "Cliente Orden", "nit": "800555444"},
    ).json()
    seller_id = client.get("/api/v1/auth/session").json()["user_id"]
    quote = client.post(
        "/api/v1/quotes",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "customer_id": customer["id"],
            "seller_id": seller_id,
            "lines": [{"description": "Svc", "quantity": 1, "unit_price": {"amount": "100.00", "currency": "COP"}, "tax_rate": "0.00"}],
            "additional_charges": [],
            "conditions": "",
        },
    ).json()
    bad_convert = client.post(f"/api/v1/quotes/{quote['id']}/convert-to-order", headers={**headers, "Idempotency-Key": str(uuid4())})
    assert bad_convert.status_code == 409, bad_convert.text

    issued = client.post(f"/api/v1/quotes/{quote['id']}/issue", headers={**headers, "Idempotency-Key": str(uuid4()), "If-Match": str(quote["version"])}, json={}).json()
    client.post(f"/api/v1/quotes/{quote['id']}/public-link", headers=headers, json={"reason": "USER_REQUEST"})
    client.post(f"/api/v1/quotes/{quote['id']}/share", headers={**headers, "Idempotency-Key": str(uuid4()), "If-Match": str(issued["version"])}, json={"channel": "MANUAL"})
    accepted = client.post(
        f"/api/v1/quotes/{quote['id']}/responses",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"type": "ACEPTAR", "channel": "OTRO"},
    )
    assert accepted.status_code == 200, accepted.text
    first = client.post(f"/api/v1/quotes/{quote['id']}/convert-to-order", headers={**headers, "Idempotency-Key": str(uuid4())})
    second = client.post(f"/api/v1/quotes/{quote['id']}/convert-to-order", headers={**headers, "Idempotency-Key": str(uuid4())})
    assert first.status_code == 200, first.text
    assert second.status_code == 409, second.text
    order_id = first.json()["id"]
    invalid = client.patch(
        f"/api/v1/orders/{order_id}",
        headers={**headers, "Idempotency-Key": str(uuid4()), "If-Match": "1"},
        json={"state": "COMPLETADO"},
    )
    assert invalid.status_code == 409, invalid.text


def test_telegram_polling_links_customer(db_session):
    _seed(db_session)
    app = create_app(_telegram_settings())
    fake = FakeTelegram()
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = fake

    with TestClient(app) as client:
        login = client.post(
            "/api/v1/auth/login", json={"email": "admin@pruebas.test", "password": "Cambiar1234!"}
        )
        assert login.status_code == 200, login.text
        admin_headers = {"X-CSRF-Token": login.json()["csrf_token"]}
        created_seller = client.post(
            "/api/v1/users",
            headers={**admin_headers, "Idempotency-Key": str(uuid4())},
            json={
                "full_name": "Vendedora Telegram",
                "email": "vendedora-telegram@pruebas.test",
                "password": "Vendedora123!",
                "role": "SELLER",
            },
        )
        assert created_seller.status_code == 201, created_seller.text
        seller_login = client.post(
            "/api/v1/auth/login",
            json={"email": "vendedora-telegram@pruebas.test", "password": "Vendedora123!"},
        )
        assert seller_login.status_code == 200, seller_login.text
        headers = {"X-CSRF-Token": seller_login.json()["csrf_token"]}

        customer = client.post(
            "/api/v1/customers",
            headers={**headers, "Idempotency-Key": str(uuid4())},
            json={"nombre": "Cliente Telegram", "nit": "800111222"},
        )
        assert customer.status_code == 201, customer.text
        customer_id = customer.json()["id"]

        link = client.post(
            f"/api/v1/customers/{customer_id}/telegram/link",
            headers={**headers, "Idempotency-Key": str(uuid4())},
        )
        assert link.status_code == 201, link.text
        code = link.json()["deep_link"].split("start=", 1)[1]

        fake.updates.append(
            {
                "update_id": 1,
                "message": {
                    "text": f"/start {code}",
                    "chat": {"id": "555"},
                    "from": {"username": "cliente_tg"},
                },
            }
        )

        status = None
        deadline = time.time() + 5
        while time.time() < deadline:
            detail = client.get(f"/api/v1/customers/{customer_id}")
            status = detail.json()["telegram"]["status"]
            if status == "LINKED":
                break
            time.sleep(0.2)

        assert status == "LINKED"
        assert any("Vinculado" in message["text"] for message in fake.messages)


def test_telegram_confirmation_routes_before_internal_commands(db_session):
    tenant_id, user_id = _seed(db_session)
    settings = _telegram_settings()
    app = create_app(settings)
    fake = FakeTelegram()
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = fake
    client = TestClient(app)

    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@pruebas.test", "password": "Cambiar1234!"},
    )
    assert login.status_code == 200, login.text
    headers = {"X-CSRF-Token": login.json()["csrf_token"]}
    seller_client, seller_headers, seller_id = _create_seller_client(client, headers)
    customer = seller_client.post(
        "/api/v1/customers",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={"nombre": "Cliente con cuenta interna"},
    )
    assert customer.status_code == 201, customer.text
    customer_id = customer.json()["id"]
    chat_id = "555"
    now = utc_now()

    db_session.execute(
        models.telegram_user_links.insert().values(
            tenant_id=tenant_id,
            user_id=user_id,
            chat_id=chat_id,
            status="LINKED",
            linked_at=now,
            created_at=now,
            updated_at=now,
        )
    )
    link = client.post(
        f"/api/v1/customers/{customer_id}/telegram/link",
        headers=headers,
    )
    assert link.status_code == 201, link.text
    code = link.json()["deep_link"].split("start=", 1)[1]
    TelegramService(db_session, settings, fake).handle_webhook(
        {
            "message": {
                "text": f"/start {code}",
                "chat": {"id": chat_id},
                "from": {"username": "cliente_tg"},
            }
        }
    )

    def create_delivered_quote():
        quote = seller_client.post(
            "/api/v1/quotes",
            headers={**seller_headers, "Idempotency-Key": str(uuid4())},
            json={
                "customer_id": customer_id,
                "seller_id": seller_id,
                "lines": [
                    {
                        "description": "Servicio",
                        "quantity": 1,
                        "unit_price": {"amount": "100.00", "currency": "COP"},
                        "tax_rate": "0.00",
                    }
                ],
                "additional_charges": [],
                "conditions": "",
                "valid_until": "2026-12-15",
            },
        )
        assert quote.status_code == 201, quote.text
        quote_id = quote.json()["id"]
        issued = client.post(
            f"/api/v1/quotes/{quote_id}/issue",
            headers={
                **headers,
                "Idempotency-Key": str(uuid4()),
                "If-Match": str(quote.json()["version"]),
            },
            json={},
        )
        assert issued.status_code == 200, issued.text
        shared = client.post(
            f"/api/v1/quotes/{quote_id}/share/telegram",
            headers={
                **headers,
                "Idempotency-Key": str(uuid4()),
                "If-Match": str(issued.json()["version"]),
            },
        )
        assert shared.status_code == 200, shared.text
        callback_data = fake.messages[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
        TelegramService(db_session, settings, fake).handle_webhook(
            {
                "callback_query": {
                    "id": f"callback-{quote_id}",
                    "data": callback_data,
                    "message": {"chat": {"id": chat_id}, "text": "Cotización enviada"},
                }
            }
        )
        return quote_id

    accepted_quote_id = create_delivered_quote()
    TelegramService(db_session, settings, fake).handle_webhook(
        {"message": {"chat": {"id": chat_id}, "text": "SI"}}
    )
    assert fake.messages[-1]["text"] == "Aceptación registrada."
    accepted_status = db_session.execute(
        select(models.quote_versions.c.status).where(models.quote_versions.c.id == accepted_quote_id)
    ).scalar_one()
    assert accepted_status == "ACEPTADA"

    cancelled_quote_id = create_delivered_quote()
    TelegramService(db_session, settings, fake).handle_webhook(
        {"message": {"chat": {"id": chat_id}, "text": "NO"}}
    )
    assert fake.messages[-1]["text"] == "Acción cancelada."
    cancelled_status = db_session.execute(
        select(models.quote_versions.c.status).where(models.quote_versions.c.id == cancelled_quote_id)
    ).scalar_one()
    assert cancelled_status == "ENVIADA"


def test_create_and_fetch_quote_with_additional_charges(db_session):
    seller_client, seller_headers = _seller_client(db_session)
    seller_id = seller_client.get("/api/v1/auth/session").json()["user_id"]
    customer = seller_client.post(
        "/api/v1/customers",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={"nombre": "Cliente con adicionales"},
    )
    assert customer.status_code == 201, customer.text

    created = seller_client.post(
        "/api/v1/quotes",
        headers={**seller_headers, "Idempotency-Key": str(uuid4())},
        json={
            "customer_id": customer.json()["id"],
            "seller_id": seller_id,
            "lines": [
                {
                    "description": "Servicio profesional",
                    "unit": "unidad",
                    "quantity": 1,
                    "unit_price": {"amount": "1000.00", "currency": "COP"},
                    "tax_rate": "19.00",
                }
            ],
            "additional_charges": [
                {
                    "kind": "OTRO",
                    "description": "Globos",
                    "unit": "unidad",
                    "amount": {"amount": "100.00", "currency": "COP"},
                    "taxable": False,
                    "tax_rate": "0.00",
                },
                {
                    "kind": "ENVIO",
                    "description": "Transporte",
                    "unit": "unidad",
                    "amount": {"amount": "200.00", "currency": "COP"},
                    "taxable": True,
                    "tax_rate": "19.00",
                },
            ],
            "conditions": "Vigencia 15 días",
            "notes": "Ninguna",
            "valid_until": "2026-12-17",
        },
    )
    assert created.status_code == 201, created.text
    body = created.json()
    assert len(body["additional_charges"]) == 2
    assert body["additional_charges"][0]["tax"] == {"amount": "0.00", "currency": "COP"}
    assert body["additional_charges"][0]["total"] == {"amount": "100.00", "currency": "COP"}
    assert body["additional_charges"][1]["tax"] == {"amount": "38.00", "currency": "COP"}
    assert body["additional_charges"][1]["total"] == {"amount": "238.00", "currency": "COP"}
    assert body["totals"]["total"] == {"amount": "1528.00", "currency": "COP"}

    fetched = seller_client.get(f"/api/v1/quotes/{body['id']}")
    assert fetched.status_code == 200, fetched.text
    assert fetched.json()["additional_charges"] == body["additional_charges"]

    listed = seller_client.get("/api/v1/quotes")
    assert listed.status_code == 200, listed.text
    assert any(item["id"] == body["id"] for item in listed.json()["items"])
