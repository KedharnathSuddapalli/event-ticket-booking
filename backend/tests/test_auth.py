from conftest import register, auth

def test_register_creates_user_and_returns_token(client):
    r = register(client)
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "user@example.com"
    assert body["user"]["role"] == "user"
    assert body["token"]

def test_register_duplicate_email_rejected(client):
    assert register(client).status_code == 201
    r = register(client)
    assert r.status_code in (400, 409)

def test_login_with_correct_password(client):
    register(client)
    r = client.post("/api/auth/login", json={"email": "user@example.com", "password": "secret123"})
    assert r.status_code == 200 and r.json()["token"]

def test_login_with_wrong_password_rejected(client):
    register(client)
    r = client.post("/api/auth/login", json={"email": "user@example.com", "password": "wrong"})
    assert r.status_code == 401

def test_protected_endpoint_requires_token(client):
    assert client.get("/api/events").status_code == 401

def test_protected_endpoint_rejects_bad_token(client):
    assert client.get("/api/events", headers=auth("not-a-token")).status_code == 401
