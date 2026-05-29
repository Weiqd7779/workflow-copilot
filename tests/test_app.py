import pytest
from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)

def test_read_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json() == {"message": "Welcome to Workflow-Copilot API"}

def test_create_and_read_user():
    # 當資料庫路徑毀壞時，此測試會拋出異常（SQLAlchemy OperationalError），提供除錯日誌。
    payload = {"username": "alice", "email": "alice@example.com"}
    response = client.post("/users", json=payload)
    assert response.status_code == 201
    data = response.json()
    assert "id" in data
    user_id = data["id"]

    response = client.get(f"/users/{user_id}")
    assert response.status_code == 200
    assert response.json()["username"] == "alice"
