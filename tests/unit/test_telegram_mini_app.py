import hashlib
import hmac
import json
import time

import pytest
from fastapi.testclient import TestClient

from app.api.deps import get_db
from app.application.tenant_context import TenantContext
from app.application.telegram_service import TelegramService
from app.domain.errors import UnauthorizedError
from app.infrastructure.telegram.fake_telegram import FakeTelegram
from app.main import create_app
from app.settings import Settings
from tests.integration.test_api_flow import _seed


def _init_data(telegram_user_id: int, token: str) -> str:
    data = {
        "auth_date": str(int(time.time())),
        "user": json.dumps({"id": telegram_user_id}, separators=(",", ":")),
    }
    check = "\n".join(f"{key}={value}" for key, value in sorted(data.items()))
    secret = hmac.new(b"WebAppData", token.encode(), hashlib.sha256).digest()
    data["hash"] = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
    return "&".join(f"{key}={value}" for key, value in data.items())


def test_linking_from_mini_app_enables_telegram_session(db_session):
    tenant_id, user_id = _seed(db_session)
    settings = Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        telegram_enabled=True,
        telegram_bot_token="test-token",
    )
    service = TelegramService(db_session, settings, FakeTelegram())
    context = TenantContext(tenant_id, user_id, "BUSINESS_ADMIN", "test")
    init_data = _init_data(12345, "test-token")

    assert service.link_internal_user(context, init_data) == {"linked": True}
    assert service.validate_init_data(init_data)["role"] == "BUSINESS_ADMIN"


def test_invalid_mini_app_init_data_does_not_authenticate(db_session):
    settings = Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        telegram_enabled=True,
        telegram_bot_token="test-token",
    )
    service = TelegramService(db_session, settings, FakeTelegram())
    init_data = _init_data(12345, "test-token") + "&user=%7B%22id%22%3A999%7D"

    with pytest.raises(UnauthorizedError, match="initData inválido"):
        service.validate_init_data(init_data)


def test_mini_app_url_must_be_public_https_origin():
    with pytest.raises(ValueError, match="origen público HTTPS"):
        Settings(
            secret_key="test-secret-key-0123456789",
            csrf_secret="test-csrf-secret-0123456789",
            telegram_mini_app_url="http://localhost:5173",
        )


def test_start_offers_the_telegram_mini_app(db_session):
    tenant_id, _ = _seed(db_session)
    settings = Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="https://quotes.example.test",
        telegram_enabled=True,
        telegram_bot_token="test-token",
        telegram_mini_app_url="https://quotes.example.test",
    )
    fake = FakeTelegram()

    service = TelegramService(db_session, settings, fake)
    service.register_commands()
    service.handle_webhook({"message": {"text": "/start", "chat": {"id": 12345}}})

    assert fake.messages[-1]["reply_markup"]["inline_keyboard"][0][0]["web_app"]["url"] == (
        "https://quotes.example.test"
    )
    assert fake.menu_button["web_app"]["url"] == "https://quotes.example.test"


def test_mini_app_session_sets_secure_cookies_without_returning_session_token(db_session):
    _seed(db_session)
    settings = Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="https://quotes.example.test",
        telegram_enabled=True,
        telegram_bot_token="test-token",
        telegram_mini_app_url="https://quotes.example.test",
    )
    app = create_app(settings)
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = FakeTelegram()
    client = TestClient(app, base_url="https://testserver")
    init_data = _init_data(12345, "test-token")
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@pruebas.test", "password": "Cambiar1234!"},
    )
    assert login.status_code == 200
    login_cookies = login.headers.get_list("set-cookie")
    assert any(
        cookie.startswith("session=") and "HttpOnly" in cookie and "SameSite=none" in cookie and "Secure" in cookie
        for cookie in login_cookies
    )
    assert any(cookie.startswith("csrf=") and "SameSite=none" in cookie and "Secure" in cookie for cookie in login_cookies)
    linked = client.post(
        "/api/v1/telegram/miniapp/link",
        json={"initData": init_data},
        headers={"X-CSRF-Token": login.json()["csrf_token"]},
    )
    assert linked.status_code == 200

    mini_app_client = TestClient(app, base_url="https://testserver")
    response = mini_app_client.post(
        "/api/v1/telegram/miniapp/session",
        json={"initData": init_data},
    )

    assert response.status_code == 200
    assert "session_token" not in response.json()
    set_cookies = response.headers.get_list("set-cookie")
    assert any(
        cookie.startswith("session=") and "HttpOnly" in cookie and "SameSite=none" in cookie and "Secure" in cookie
        for cookie in set_cookies
    )
    session = mini_app_client.get("/api/v1/auth/session")
    assert session.status_code == 200
    assert session.json()["full_name"] == "Admin Pruebas"


def test_seller_mini_app_session_can_read_customers_and_tenant_settings(db_session):
    from uuid import uuid4

    from app.infrastructure.db import models
    from app.infrastructure.db.session import utc_now
    from app.infrastructure.security.password_hasher import PasswordHasher

    tenant_id, _ = _seed(db_session)
    seller_id = str(uuid4())
    customer_id = str(uuid4())
    platform_id = str(uuid4())
    now = utc_now()
    db_session.execute(
        models.users.insert().values(
            id=seller_id,
            tenant_id=tenant_id,
            email="seller.miniapp@pruebas.test",
            password_hash=PasswordHasher().hash("SellerPass123!"),
            must_change_password=0,
            full_name="Vendedora MiniApp",
            role="SELLER",
            state="ACTIVE",
            created_at=now,
            updated_at=now,
        )
    )
    db_session.execute(
        models.users.insert().values(
            id=platform_id,
            tenant_id=None,
            email="platform.miniapp@pruebas.test",
            password_hash=PasswordHasher().hash("PlatformPass123!"),
            must_change_password=0,
            full_name="Platform Admin",
            role="PLATFORM_ADMIN",
            state="ACTIVE",
            created_at=now,
            updated_at=now,
        )
    )
    db_session.execute(
        models.customers.insert().values(
            id=customer_id,
            tenant_id=tenant_id,
            nombre="Cliente MiniApp",
            customer_type="PERSONA",
            created_at=now,
            created_by=seller_id,
            updated_at=now,
            updated_by=seller_id,
        )
    )
    db_session.execute(
        models.telegram_user_links.insert().values(
            tenant_id=tenant_id,
            user_id=seller_id,
            chat_id="54321",
            status="LINKED",
            linked_at=now,
            created_at=now,
            updated_at=now,
        )
    )
    db_session.commit()

    settings = Settings(
        secret_key="test-secret-key-0123456789",
        csrf_secret="test-csrf-secret-0123456789",
        public_base_url="https://quotes.example.test",
        telegram_enabled=True,
        telegram_bot_token="test-token",
        telegram_mini_app_url="https://quotes.example.test",
    )
    app = create_app(settings)
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = FakeTelegram()

    seller_client = TestClient(app, base_url="https://testserver")
    session_res = seller_client.post(
        "/api/v1/telegram/miniapp/session",
        json={"initData": _init_data(54321, "test-token")},
    )
    assert session_res.status_code == 200
    assert session_res.json()["role"] == "SELLER"

    customers_res = seller_client.get("/api/v1/customers")
    assert customers_res.status_code == 200
    assert [row["nombre"] for row in customers_res.json()] == ["Cliente MiniApp"]

    settings_res = seller_client.get("/api/v1/tenant/settings")
    assert settings_res.status_code == 200
    assert "days_valid" in settings_res.json()
    assert "discount_presets" in settings_res.json()

    patch_res = seller_client.patch(
        "/api/v1/tenant/settings",
        headers={"X-CSRF-Token": session_res.json()["csrf_token"], "Idempotency-Key": str(uuid4())},
        json={"days_valid": 20},
    )
    assert patch_res.status_code == 403

    platform_client = TestClient(app, base_url="https://testserver")
    platform_login = platform_client.post(
        "/api/v1/auth/login",
        json={"email": "platform.miniapp@pruebas.test", "password": "PlatformPass123!"},
    )
    assert platform_login.status_code == 200
    assert platform_client.get("/api/v1/tenant/settings").status_code == 403
