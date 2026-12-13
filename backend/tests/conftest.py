import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import pytest
from fastapi.testclient import TestClient
from app.main import create_app

@pytest.fixture()
def client(tmp_path):
    app = create_app(str(tmp_path / "test.db"))
    with TestClient(app) as c:
        yield c

def register(client, email="user@example.com", password="secret123", role="user"):
    return client.post("/api/auth/register",
                       json={"name": "Test User", "email": email, "password": password, "role": role})

@pytest.fixture()
def user_token(client):
    r = register(client)
    assert r.status_code == 201, r.text
    return r.json()["token"]

@pytest.fixture()
def admin_token(client):
    r = register(client, email="admin@example.com", role="admin")
    assert r.status_code == 201, r.text
    return r.json()["token"]

def auth(token):
    return {"Authorization": f"Bearer {token}"}
