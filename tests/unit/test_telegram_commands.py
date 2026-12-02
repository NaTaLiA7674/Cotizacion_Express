from uuid import uuid4
import json, hashlib, hmac, time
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
        telegram_webhook_secret="secret",
    ))
    fake = FakeTelegram()
    app.dependency_overrides[get_db] = lambda: db_session
    app.state.telegram_port = fake
    # create internal user link manually
    user = db_session.execute(models.users.select()).mappings().first()
    db_session.execute(models.telegram_user_links.insert().values(tenant_id=user["tenant_id"], user_id=user["id"], chat_id="100", status="LINKED", linked_at="2026-11-30T00:00:00Z", created_at="2026-11-30T00:00:00Z", updated_at="2026-11-30T00:00:00Z"))
    db_session.commit()
    client = TestClient(app)
    r = client.post("/telegram/webhook", headers={"X-Telegram-Bot-Api-Secret-Token":"secret"}, json={"update_id":1,"message":{"text":"/mis_cotizaciones","chat":{"id":"100"},"from":{"id":100}}})
    assert r.status_code == 200
    assert any("No hay cotizaciones" in m["text"] or "$" in m["text"] for m in fake.messages)
    nueva = client.post("/telegram/webhook", headers={"X-Telegram-Bot-Api-Secret-Token":"secret"}, json={"update_id":2,"message":{"text":"/nueva","chat":{"id":"100"},"from":{"id":100}}})
    assert nueva.status_code == 200
    assert "Solo los vendedores" in fake.messages[-1]["text"]
    init_data = _sign({"id":100}, "test-token")
    s = client.post("/api/v1/telegram/miniapp/session", json={"initData": init_data})
    assert s.status_code == 200, s.text
    assert s.json()["role"] == "BUSINESS_ADMIN"
