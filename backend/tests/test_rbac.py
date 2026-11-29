def test_unauthenticated_access_denied(client):
    for path in ("/users", "/teams", "/audit-logs"):
        assert client.get(path).status_code == 401, path


def test_analyst_can_read(client, analyst_headers):
    assert client.get("/users", headers=analyst_headers).status_code == 200
    assert client.get("/teams", headers=analyst_headers).status_code == 200
    assert client.get("/audit-logs", headers=analyst_headers).status_code == 200


def test_analyst_cannot_write_users(client, analyst_headers):
    payload = {"name": "X", "email": "x@example.com", "password": "secret123", "role": "Admin"}
    assert client.post("/users", json=payload, headers=analyst_headers).status_code == 403


def test_analyst_cannot_create_teams(client, analyst_headers):
    res = client.post("/teams", json={"team_name": "Nope"}, headers=analyst_headers)
    assert res.status_code == 403


def test_analyst_cannot_delete_teams(client, analyst_headers):
    res = client.delete("/teams/1", headers=analyst_headers)
    assert res.status_code == 403


def test_admin_can_write_users(client, admin_headers):
    payload = {"name": "Temp", "email": "temp-rbac@example.com", "password": "secret123"}
    res = client.post("/users", json=payload, headers=admin_headers)
    assert res.status_code == 201
    user_id = res.json()["id"]
    assert client.delete(f"/users/{user_id}", headers=admin_headers).status_code == 200


def test_permission_model_consistency():
    from core.permissions import ROLE_ADMIN, ROLE_ANALYST, role_has_permission

    assert role_has_permission(ROLE_ADMIN, "users:write")
    assert not role_has_permission(ROLE_ANALYST, "users:write")
    assert role_has_permission(ROLE_ANALYST, "monitoring:read")
    assert not role_has_permission("Unknown Role", "users:read")
