from uuid import uuid4
from fastapi.testclient import TestClient
from sqlalchemy import select, update
from app.api.deps import get_db
from app.infrastructure.db import models
from app.main import create_app
from tests.integration.test_api_flow import _settings, _seller_client

def test_public_token_expired_and_rotated(db_session):
    client, headers = _seller_client(db_session)
    customer = client.post("/api/v1/customers", headers={**headers, "Idempotency-Key": str(uuid4())}, json={"nombre":"C","nit":"1"}).json()
    seller_id = client.get("/api/v1/auth/session").json()["user_id"]
    quote = client.post("/api/v1/quotes", headers={**headers, "Idempotency-Key": str(uuid4())}, json={"customer_id":customer["id"],"seller_id":seller_id,"lines":[{"description":"S","quantity":1,"unit_price":{"amount":"100.00","currency":"COP"},"tax_rate":"0.00"}],"additional_charges":[],"conditions":""}).json()
    issued = client.post(f"/api/v1/quotes/{quote['id']}/issue", headers={**headers,"Idempotency-Key":str(uuid4()),"If-Match":str(quote["version"])}, json={}).json()
    link1 = client.post(f"/api/v1/quotes/{quote['id']}/public-link", headers=headers, json={"reason":"USER_REQUEST"}).json()
    token1 = link1["public_url"].rsplit('/',1)[-1]
    link2 = client.post(f"/api/v1/quotes/{quote['id']}/public-link", headers=headers, json={"reason":"USER_REQUEST"}).json()
    token2 = link2["public_url"].rsplit('/',1)[-1]
    assert token1 != token2
    old = client.get(f"/public/v1/quotes/{token1}")
    assert old.status_code == 404
    # expire by setting valid_until in past
    db_session.execute(update(models.quote_versions).where(models.quote_versions.c.id==quote['id']).values(valid_until="2000-01-01T00:00:00Z"))
    db_session.execute(update(models.public_tokens).where(models.public_tokens.c.token_hash!=None).where(models.public_tokens.c.quote_version_id==quote['id']).values(expires_at_action="2000-01-01T00:00:00Z"))
    db_session.commit()
    new = client.get(f"/public/v1/quotes/{token2}")
    assert new.status_code in (404,409)
