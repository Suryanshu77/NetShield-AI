def test_list_logs_requires_auth(client):
    assert client.get("/audit-logs").status_code == 401


def test_logs_have_expected_shape(client, admin_headers):
    res = client.get("/audit-logs?limit=10", headers=admin_headers)
    assert res.status_code == 200
    logs = res.json()
    assert len(logs) >= 1
    for entry in logs:
        assert set(entry) >= {"id", "user", "action", "category", "created_at"}
        assert entry["user"]
        assert entry["action"]


def test_logs_are_newest_first(client, admin_headers):
    logs = client.get("/audit-logs?limit=50", headers=admin_headers).json()
    timestamps = [e["created_at"] for e in logs]
    assert timestamps == sorted(timestamps, reverse=True)


def test_category_filter(client, admin_headers):
    res = client.get("/audit-logs?category=auth", headers=admin_headers)
    assert res.status_code == 200
    assert all(e["category"] == "auth" for e in res.json())


def test_log_limit_and_offset(client, admin_headers):
    page1 = client.get("/audit-logs?limit=2&offset=0", headers=admin_headers).json()
    page2 = client.get("/audit-logs?limit=2&offset=2", headers=admin_headers).json()
    assert len(page1) <= 2
    if len(page1) == 2 and page2:
        assert page1[0]["id"] != page2[0]["id"]


def test_count_endpoint(client, admin_headers):
    res = client.get("/audit-logs/count", headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["count"] >= 1


def test_create_manual_log(client, analyst_headers):
    payload = {"action": "Analyst noted suspicious port scan", "category": "investigation"}
    res = client.post("/audit-logs", json=payload, headers=analyst_headers)
    assert res.status_code == 201
    body = res.json()
    assert body["user"] == "Rahul"
    assert body["action"] == payload["action"]


def test_manual_log_records_creator(client, admin_headers):
    payload = {"action": "Manual admin entry", "category": "general"}
    res = client.post("/audit-logs", json=payload, headers=admin_headers)
    assert res.status_code == 201
    assert res.json()["user"] == "Rohit"


def test_empty_action_rejected(client, admin_headers):
    res = client.post("/audit-logs", json={"action": ""}, headers=admin_headers)
    assert res.status_code == 422


def test_user_management_actions_are_audited(client, admin_headers):
    import uuid

    email = f"audit-{uuid.uuid4().hex[:8]}@example.com"
    created = client.post(
        "/users",
        json={"name": "AuditTarget", "email": email, "password": "secret123"},
        headers=admin_headers,
    )
    assert created.status_code == 201
    client.delete(f"/users/{created.json()['id']}", headers=admin_headers)
    logs = client.get("/audit-logs?category=user_management&limit=50", headers=admin_headers).json()
    assert any(email in e["action"] for e in logs)
