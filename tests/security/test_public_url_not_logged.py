from uuid import uuid4
from app.infrastructure.security.rate_limiter import rate_limiter
from tests.integration.test_api_flow import _seller_client


def test_public_url_not_logged(db_session, caplog):
    client, headers = _seller_client(db_session)
    customer = client.post("/api/v1/customers", headers={**headers, "Idempotency-Key": str(uuid4())}, json={"nombre":"Log","nit":"9"}).json()
    seller_id = client.get("/api/v1/auth/session").json()["user_id"]
    quote = client.post("/api/v1/quotes", headers={**headers, "Idempotency-Key": str(uuid4())}, json={"customer_id":customer["id"],"seller_id":seller_id,"lines":[{"description":"S","quantity":1,"unit_price":{"amount":"100.00","currency":"COP"},"tax_rate":"0.00"}],"additional_charges":[],"conditions":""}).json()
    issued = client.post(f"/api/v1/quotes/{quote['id']}/issue", headers={**headers,"Idempotency-Key":str(uuid4()),"If-Match":str(quote["version"])}, json={}).json()
    caplog.set_level("INFO")
    link = client.post(f"/api/v1/quotes/{quote['id']}/public-link", headers=headers, json={"reason":"USER_REQUEST"}).json()
    token = link["public_url"].rsplit('/',1)[-1]
    logs = "\n".join(r.getMessage() for r in caplog.records)
    assert token not in logs
    assert "/c/" not in logs or "***" in logs
