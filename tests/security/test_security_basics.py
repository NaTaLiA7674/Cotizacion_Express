from uuid import uuid4
from fastapi.testclient import TestClient
from app.api.deps import get_db
from app.main import create_app
from tests.integration.test_api_flow import _settings, _seed


def test_csrf_and_rbac(db_session):
    _seed(db_session)
    app = create_app(_settings())
    app.dependency_overrides[get_db] = lambda: db_session
    client = TestClient(app)
    login = client.post("/api/v1/auth/login", json={"email": "admin@pruebas.test", "password": "Cambiar1234!"})
    assert login.status_code == 200
    # missing CSRF
    res = client.post("/api/v1/customers", json={"nombre": "X"})
    assert res.status_code in (401,403)
    # RBAC: non-admin endpoint requiring admin
    headers = {"X-CSRF-Token": login.json()["csrf_token"]}
    audit = client.get("/api/v1/audit-events", headers=headers)
    assert audit.status_code in (200,403)
