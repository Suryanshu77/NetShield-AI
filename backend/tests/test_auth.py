def test_health(client):
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json() == {"status": "ok"}


def test_login_success(client):
    res = client.post("/login", json={"email": "admin@gmail.com", "password": "admin123"})
    assert res.status_code == 200
    body = res.json()
    assert body["message"] == "Login Successful"
    assert body["access_token"]
    assert body["user"]["role"] == "Admin"
    assert body["user"]["email"] == "admin@gmail.com"
    assert "password" not in body["user"]
    assert "hashed_password" not in body["user"]


def test_login_wrong_password(client):
    res = client.post("/login", json={"email": "admin@gmail.com", "password": "nope"})
    assert res.status_code == 401


def test_login_unknown_user(client):
    res = client.post("/login", json={"email": "ghost@example.com", "password": "x"})
    assert res.status_code == 401


def test_login_invalid_email_shape(client):
    res = client.post("/login", json={"email": "not-an-email", "password": "x"})
    assert res.status_code == 422


def test_me_requires_auth(client):
    assert client.get("/auth/me").status_code == 401


def test_me_returns_current_user(client, analyst_headers):
    res = client.get("/auth/me", headers=analyst_headers)
    assert res.status_code == 200
    assert res.json()["email"] == "rahul@gmail.com"


def test_me_rejects_garbage_token(client):
    res = client.get("/auth/me", headers={"Authorization": "Bearer garbage"})
    assert res.status_code == 401


def test_logout_revokes_session(client):
    res = client.post("/login", json={"email": "admin@gmail.com", "password": "admin123"})
    token = res.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}
    assert client.get("/auth/me", headers=headers).status_code == 200
    out = client.post("/logout", headers=headers)
    assert out.status_code == 200
    assert client.get("/auth/me", headers=headers).status_code == 401


def test_failed_login_is_audited(client, admin_headers):
    client.post("/login", json={"email": "admin@gmail.com", "password": "bad"})
    res = client.get("/audit-logs?limit=50", headers=admin_headers)
    actions = [e["action"] for e in res.json()]
    assert any("Failed login attempt" in a for a in actions)
