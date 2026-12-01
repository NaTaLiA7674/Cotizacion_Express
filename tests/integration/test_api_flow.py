import base64
import re
import time
import zlib
from uuid import uuid4

from fastapi.testclient import TestClient
from sqlalchemy import select

from app.api.deps import get_db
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


def test_quote_lifecycle(db_session):
    client, headers = _client(db_session)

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
    client, headers = _client(db_session)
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


def test_order_conversion_rejects_invalid_state_and_duplicate(db_session):
    client, headers = _client(db_session)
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
        headers = {"X-CSRF-Token": login.json()["csrf_token"]}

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
