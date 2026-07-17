"""Feature 01 — Auth endpoint tests."""


def test_login_valid_email(client):
    res = client.post("/api/auth/login", json={"email": "priya@demo.com"})
    assert res.status_code == 200
    data = res.json()
    assert data["email"] == "priya@demo.com"
    assert data["app_role"] == "EMPLOYEE"


def test_login_unknown_email(client):
    res = client.post("/api/auth/login", json={"email": "nobody@example.com"})
    assert res.status_code == 404
    assert "not found" in res.json()["detail"].lower()


def test_me_valid_user(client):
    res = client.get("/api/auth/me", headers={"X-User-Id": "4"})
    assert res.status_code == 200
    assert res.json()["id"] == 4


def test_me_missing_header(client):
    res = client.get("/api/auth/me")
    assert res.status_code == 401


def test_me_invalid_user_id(client):
    res = client.get("/api/auth/me", headers={"X-User-Id": "9999"})
    assert res.status_code == 401
