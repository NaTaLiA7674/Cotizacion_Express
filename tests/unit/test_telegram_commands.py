from uuid import uuid4
import json, hashlib, hmac, time
from urllib.parse import parse_qs, urlparse
from fastapi.testclient import TestClient
from app.api.deps import get_db
from app.infrastructure.db import models
from app.infrastructure.telegram.fake_telegram import FakeTelegram
from app.main import create_app
from tests.integration.test_api_flow import _seed
from app.settings import Settings


def _sign(init_user, token):
    data = {"auth_date": str(int(time.time())), "query_id": "AAHdF6IQAAAAAN0XohDhrOrc", "user": json.dumps(init_user, separators=(',',':'))}
    check = "\n".join(f"{k}={v}" for k,v in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return "&".join(f"{k}={v}" for k,v in data.items())


def _registration_client(db_session):
    app = create_app(Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="http://testserver",
        db_path="var/test_cotizacion_express.db",
        telegram_enabled=True,
        telegram_mode="webhook",
        telegram_bot_token="test-token",
        telegram_mini_app_url="https://mini.example.test",
        telegram_webhook_secret="test-webhook-secret",
    ))
    fake = FakeTelegram()
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = fake
    return TestClient(app), fake


def _send_unlinked_message(client, update_id, text, chat_id="505", chat_type="private"):
    return client.post(
        "/telegram/webhook",
        headers={"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"},
        json={
            "update_id": update_id,
            "message": {
                "text": text,
                "chat": {"id": chat_id, "type": chat_type},
                "from": {"id": int(chat_id)},
            },
        },
    )


def test_telegram_commands_and_miniapp(db_session):
    _seed(db_session)
    app = create_app(Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="http://testserver",
        db_path="var/test_cotizacion_express.db",
        telegram_enabled=True,
        telegram_mode="webhook",
        telegram_bot_token="test-token",
        telegram_bot_username="test_bot",
        telegram_webhook_secret="test-webhook-secret",
    ))
    fake = FakeTelegram()
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = fake
    # create internal user link manually
    user = db_session.execute(models.users.select()).mappings().first()
    db_session.execute(models.telegram_user_links.insert().values(tenant_id=user["tenant_id"], user_id=user["id"], chat_id="100", status="LINKED", linked_at="2026-11-30T00:00:00Z", created_at="2026-11-30T00:00:00Z", updated_at="2026-11-30T00:00:00Z"))
    db_session.commit()
    client = TestClient(app)
    r = client.post("/telegram/webhook", headers={"X-Telegram-Bot-Api-Secret-Token":"test-webhook-secret"}, json={"update_id":1,"message":{"text":"/mis_cotizaciones","chat":{"id":"100"},"from":{"id":100}}})
    assert r.status_code == 200
    assert any("No hay cotizaciones" in m["text"] or "$" in m["text"] for m in fake.messages)
    nueva = client.post("/telegram/webhook", headers={"X-Telegram-Bot-Api-Secret-Token":"test-webhook-secret"}, json={"update_id":2,"message":{"text":"/nueva","chat":{"id":"100"},"from":{"id":100}}})
    assert nueva.status_code == 200
    assert "Solo los vendedores" in fake.messages[-1]["text"]
    init_data = _sign({"id":100}, "test-token")
    s = client.post("/api/v1/telegram/miniapp/session", json={"initData": init_data})
    assert s.status_code == 200, s.text
    assert s.json()["role"] == "BUSINESS_ADMIN"


def test_admin_menu_and_natural_language_open_role_scoped_user_management(db_session):
    tenant_id, user_id = _seed(db_session)
    db_session.execute(
        models.telegram_user_links.insert().values(
            tenant_id=tenant_id,
            user_id=user_id,
            chat_id="101",
            status="LINKED",
            linked_at="2026-11-30T00:00:00Z",
            created_at="2026-11-30T00:00:00Z",
            updated_at="2026-11-30T00:00:00Z",
        )
    )
    db_session.commit()
    app = create_app(Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="http://testserver",
        db_path="var/test_cotizacion_express.db",
        telegram_enabled=True,
        telegram_mode="webhook",
        telegram_bot_token="test-token",
        telegram_mini_app_url="https://mini.example.test",
        telegram_webhook_secret="test-webhook-secret",
    ))
    fake = FakeTelegram()
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = fake
    client = TestClient(app)
    headers = {"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"}

    menu = client.post(
        "/telegram/webhook",
        headers=headers,
        json={"update_id": 10, "message": {"text": "/menu", "chat": {"id": "101"}}},
    )
    assert menu.status_code == 200
    keyboard = fake.messages[-1]["reply_markup"]["keyboard"]
    labels = [button["text"] if isinstance(button, dict) else button for row in keyboard for button in row]
    assert any("Usuarios" in label for label in labels)
    assert not any("Crear cotización" in label for label in labels)

    request = client.post(
        "/telegram/webhook",
        headers=headers,
        json={"update_id": 11, "message": {"text": "Quiero registrar un usuario", "chat": {"id": "101"}}},
    )
    assert request.status_code == 200
    button = fake.messages[-1]["reply_markup"]["inline_keyboard"][0][0]
    assert button["web_app"]["url"] == "https://mini.example.test/usuarios"


def test_seller_creates_quote_with_guided_telegram_flow(db_session):
    tenant_id, _ = _seed(db_session)
    seller_id = str(uuid4())
    customer_id = str(uuid4())
    catalog_id = str(uuid4())
    now = "2026-11-30T00:00:00Z"
    db_session.execute(
        models.users.insert().values(
            id=seller_id,
            tenant_id=tenant_id,
            email="seller@pruebas.test",
            password_hash="unused",
            full_name="Vendedora",
            role="SELLER",
            state="ACTIVE",
            created_at=now,
            updated_at=now,
        )
    )
    db_session.execute(
        models.customers.insert().values(
            id=customer_id,
            tenant_id=tenant_id,
            nombre="Cliente Uno",
        )
    )
    db_session.execute(
        models.catalog_items.insert().values(
            id=catalog_id,
            tenant_id=tenant_id,
            sku="SKU-1",
            name="Servicio de prueba",
            unit="unidad",
            unit_price_cents=5000,
            active=1,
        )
    )
    db_session.execute(
        models.telegram_user_links.insert().values(
            tenant_id=tenant_id,
            user_id=seller_id,
            chat_id="202",
            status="LINKED",
            linked_at=now,
            created_at=now,
            updated_at=now,
        )
    )
    db_session.commit()

    app = create_app(Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="http://testserver",
        db_path="var/test_cotizacion_express.db",
        telegram_enabled=True,
        telegram_mode="webhook",
        telegram_bot_token="test-token",
        telegram_mini_app_url="https://mini.example.test",
        telegram_webhook_secret="test-webhook-secret",
    ))
    fake = FakeTelegram()
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = fake
    client = TestClient(app)
    headers = {"X-Telegram-Bot-Api-Secret-Token": "test-webhook-secret"}

    denied = client.post(
        "/telegram/webhook",
        headers=headers,
        json={
            "update_id": 19,
            "message": {
                "text": "Quiero registrar un usuario",
                "chat": {"id": "202"},
            },
        },
    )
    assert denied.status_code == 200
    assert "No tienes permiso" in fake.messages[-1]["text"]
    assert "inline_keyboard" not in (fake.messages[-1]["reply_markup"] or {})

    started = client.post(
        "/telegram/webhook",
        headers=headers,
        json={
            "update_id": 20,
            "message": {
                "text": "Quiero crear una nueva cotización",
                "chat": {"id": "202"},
            },
        },
    )
    assert started.status_code == 200
    assert fake.messages[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"q:c:{customer_id}"

    customer_selected = client.post(
        "/telegram/webhook",
        headers=headers,
        json={
            "update_id": 21,
            "callback_query": {
                "id": "quote-customer",
                "data": f"q:c:{customer_id}",
                "message": {"chat": {"id": "202"}},
            },
        },
    )
    assert customer_selected.status_code == 200
    assert fake.messages[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"] == f"q:i:{catalog_id}"

    item_selected = client.post(
        "/telegram/webhook",
        headers=headers,
        json={
            "update_id": 22,
            "callback_query": {
                "id": "quote-item",
                "data": f"q:i:{catalog_id}",
                "message": {"chat": {"id": "202"}},
            },
        },
    )
    assert item_selected.status_code == 200
    quantity = client.post(
        "/telegram/webhook",
        headers=headers,
        json={"update_id": 23, "message": {"text": "2", "chat": {"id": "202"}}},
    )
    assert quantity.status_code == 200
    actions = fake.messages[-1]["reply_markup"]["inline_keyboard"]
    assert any(button["text"] == "Crear borrador" for row in actions for button in row)

    created = client.post(
        "/telegram/webhook",
        headers=headers,
        json={
            "update_id": 24,
            "callback_query": {
                "id": "quote-confirm",
                "data": "q:confirm",
                "message": {"chat": {"id": "202"}},
            },
        },
    )
    assert created.status_code == 200
    assert "Borrador creado" in fake.messages[-1]["text"]
    quote = db_session.execute(
        models.quote_versions.select().where(
            models.quote_versions.c.tenant_id == tenant_id,
            models.quote_versions.c.seller_id == seller_id,
        )
    ).mappings().one()
    assert quote["customer_id"] == customer_id
    assert quote["total_cents"] == 10000

    before = db_session.execute(models.tenants.select()).all()
    denied_business = client.post(
        "/telegram/webhook",
        headers=headers,
        json={
            "update_id": 25,
            "message": {
                "text": "/crear_negocio",
                "chat": {"id": "202", "type": "private"},
                "from": {"id": 202},
            },
        },
    )
    assert denied_business.status_code == 200
    assert "no pueden registrar otro negocio" in fake.messages[-1]["text"]
    assert len(db_session.execute(models.tenants.select()).all()) == len(before)


def test_unlinked_telegram_registers_business_and_becomes_its_admin(db_session):
    _seed(db_session)
    client, fake = _registration_client(db_session)

    started = _send_unlinked_message(client, 100, "/start")
    assert started.status_code == 200
    keyboard = fake.messages[-1]["reply_markup"]["keyboard"]
    assert keyboard[0] == ["🏢 Crear mi negocio"]

    assert _send_unlinked_message(client, 101, "/crear_negocio").status_code == 200
    for update_id, text in enumerate(
        [
            "Panadería La Esquina",
            "900123456",
            "contacto@panaderia.test",
            "/omitir",
            "/omitir",
            "Administradora de Prueba",
            "admin.panaderia@pruebas.test",
            "CONFIRMAR",
        ],
        start=102,
    ):
        response = _send_unlinked_message(client, update_id, text)
        assert response.status_code == 200, response.text

    tenant = db_session.execute(
        models.tenants.select().where(models.tenants.c.nit == "900123456")
    ).mappings().one()
    admin = db_session.execute(
        models.users.select().where(models.users.c.tenant_id == tenant["id"])
    ).mappings().one()
    link = db_session.execute(
        models.telegram_user_links.select().where(
            models.telegram_user_links.c.chat_id == "505"
        )
    ).mappings().one()
    assert tenant["activo"] == 1
    assert admin["role"] == "BUSINESS_ADMIN"
    assert admin["must_change_password"] == 0
    assert link["tenant_id"] == tenant["id"]
    assert link["user_id"] == admin["id"]
    assert "no se verificó" in fake.messages[-1]["text"]

    miniapp = client.post(
        "/api/v1/telegram/miniapp/session",
        json={"initData": _sign({"id": 505}, "test-token")},
    )
    assert miniapp.status_code == 200
    assert miniapp.json()["role"] == "BUSINESS_ADMIN"
    assert miniapp.json()["tenant_id"] == tenant["id"]

    setup_url = fake.messages[-1]["reply_markup"]["inline_keyboard"][0][0]["url"]
    token = parse_qs(urlparse(setup_url).query)["token"][0]
    reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "NewBusinessPass123!"},
    )
    assert reset.status_code == 204
    reused_reset = client.post(
        "/api/v1/auth/password/reset",
        json={"token": token, "new_password": "AnotherBusinessPass123!"},
    )
    assert reused_reset.status_code == 404
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin.panaderia@pruebas.test", "password": "NewBusinessPass123!"},
    )
    assert login.status_code == 200
    assert login.json()["role"] == "BUSINESS_ADMIN"

    duplicate = _send_unlinked_message(client, 110, "CONFIRMAR")
    assert duplicate.status_code == 200
    assert len(
        db_session.execute(
            models.tenants.select().where(models.tenants.c.nit == "900123456")
        ).all()
    ) == 1


def test_business_registration_is_private_and_linked_customers_are_denied(db_session):
    tenant_id, _ = _seed(db_session)
    customer_id = str(uuid4())
    now = "2026-11-30T00:00:00Z"
    db_session.execute(
        models.customers.insert().values(
            id=customer_id,
            tenant_id=tenant_id,
            nombre="Cliente Vinculado",
        )
    )
    db_session.execute(
        models.telegram_customer_links.insert().values(
            tenant_id=tenant_id,
            customer_id=customer_id,
            chat_id="606",
            status="LINKED",
            linked_at=now,
            created_at=now,
            updated_at=now,
        )
    )
    db_session.commit()
    client, fake = _registration_client(db_session)

    group = _send_unlinked_message(client, 200, "/crear_negocio", "707", "group")
    assert group.status_code == 200
    assert "chat privado" in fake.messages[-1]["text"]

    linked_customer = _send_unlinked_message(client, 201, "/crear_negocio", "606")
    assert linked_customer.status_code == 200
    assert "no puede registrar un negocio" in fake.messages[-1]["text"]
    assert len(db_session.execute(models.tenants.select()).all()) == 1
