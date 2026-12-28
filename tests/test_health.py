from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health_check():
    response = client.get("/health")

    assert response.status_code == 200

    data = response.json()

    assert data["status"] == "healthy"
    assert data["service"] == "financial-transaction-engine"

def test_unknown_endpoint():
    response = client.get("/unknown")

    assert response.status_code == 404

def test_health_invalid_method():
    response = client.post("/health")

    assert response.status_code == 405
