import pytest


@pytest.fixture()
def unique_email():
    import uuid

    return f"user-{uuid.uuid4().hex[:10]}@example.com"


def test_list_users_hides_passwords(client, admin_headers):
    res = client.get("/users", headers=admin_headers)
    assert res.status_code == 200
    users = res.json()
    assert len(users) >= 2
    for user in users:
        assert "password" not in user
        assert "hashed_password" not in user


def test_create_update_delete_user_cycle(client, admin_headers, unique_email):
    payload = {"name": "Charlie", "email": unique_email, "password": "secret123", "role": "Security Analyst"}
    res = client.post("/users", json=payload, headers=admin_headers)
    assert res.status_code == 201
    user = res.json()
    uid = user["id"]
    assert user["role"] == "Security Analyst"
    assert user["is_active"] is True

    res = client.put(f"/users/{uid}", json={"role": "Admin", "name": "Charles"}, headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["role"] == "Admin"
    assert res.json()["name"] == "Charles"

    res = client.put(f"/users/{uid}", json={"is_active": False}, headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["is_active"] is False

    res = client.delete(f"/users/{uid}", headers=admin_headers)
    assert res.status_code == 200
    assert client.get("/users", headers=admin_headers).json() and all(
        u["id"] != uid for u in client.get("/users", headers=admin_headers).json()
    )


def test_deactivated_user_cannot_login(client, admin_headers, unique_email):
    payload = {"name": "Dormant", "email": unique_email, "password": "secret123"}
    user = client.post("/users", json=payload, headers=admin_headers).json()
    client.put(f"/users/{user['id']}", json={"is_active": False}, headers=admin_headers)
    res = client.post("/login", json={"email": unique_email, "password": "secret123"})
    assert res.status_code == 401


def test_duplicate_email_rejected(client, admin_headers):
    payload = {"name": "Dup", "email": "dup-check@example.com", "password": "secret123"}
    assert client.post("/users", json=payload, headers=admin_headers).status_code == 201
    res = client.post("/users", json=payload, headers=admin_headers)
    assert res.status_code == 409
    client.delete(
        f"/users/{client.get('/users', headers=admin_headers).json()[-1]['id']}",
        headers=admin_headers,
    )


def test_invalid_role_rejected(client, admin_headers, unique_email):
    payload = {"name": "Bad", "email": unique_email, "password": "secret123", "role": "Superuser"}
    assert client.post("/users", json=payload, headers=admin_headers).status_code == 422


def test_weak_password_rejected(client, admin_headers, unique_email):
    payload = {"name": "Weak", "email": unique_email, "password": "123"}
    assert client.post("/users", json=payload, headers=admin_headers).status_code == 422


def test_cannot_delete_self(client, admin_headers):
    me = client.get("/auth/me", headers=admin_headers).json()
    res = client.delete(f"/users/{me['id']}", headers=admin_headers)
    assert res.status_code == 409


def test_update_to_duplicate_email_rejected(client, admin_headers, unique_email):
    first = client.post(
        "/users",
        json={"name": "A", "email": unique_email, "password": "secret123"},
        headers=admin_headers,
    ).json()
    second = client.post(
        "/users",
        json={"name": "B", "email": f"other-{unique_email}", "password": "secret123"},
        headers=admin_headers,
    ).json()
    res = client.put(f"/users/{second['id']}", json={"email": unique_email}, headers=admin_headers)
    assert res.status_code == 409
    client.delete(f"/users/{first['id']}", headers=admin_headers)
    client.delete(f"/users/{second['id']}", headers=admin_headers)


def test_password_is_hashed_in_database(db, admin_headers):
    from sqlalchemy import select

    from db.models import User

    user = db.scalar(select(User).where(User.email == "admin@gmail.com"))
    assert user.hashed_password != "admin123"
    assert user.hashed_password.startswith("$2")
