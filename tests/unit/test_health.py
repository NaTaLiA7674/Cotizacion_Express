from fastapi.testclient import TestClient

from app.main import create_app


def test_ac021_health_is_public_and_has_correlation_id():
    client = TestClient(create_app())
    response = client.get("/health", headers={"X-Correlation-Id": "test-correlation"})
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": "1.0.0"}
    assert response.headers["X-Correlation-Id"] == "test-correlation"


def test_ac021_health_generates_correlation_id():
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["X-Correlation-Id"]
