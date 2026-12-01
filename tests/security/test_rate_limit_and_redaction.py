from uuid import uuid4
from fastapi.testclient import TestClient
from app.api.deps import get_db
from app.infrastructure.security.rate_limiter import rate_limiter
from app.main import create_app
from tests.integration.test_api_flow import _settings, _client


def test_rate_limit_and_token_redaction(db_session, caplog):
    client, headers = _client(db_session)
    # token manipulation
    bad = client.get("/public/v1/quotes/not-a-real-token")
    assert bad.status_code in (404,429)

    rate_limiter._events.clear()
    responses = []
    for _ in range(12):
        responses.append(client.post("/api/v1/auth/login", json={"email": "admin@pruebas.test", "password": "bad-password-123"}))
    assert any(r.status_code in (401, 429) for r in responses)
    joined = "\n".join(rec.getMessage() for rec in caplog.records)
    assert "bad-password-123" not in joined
