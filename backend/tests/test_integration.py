"""End-to-end integration tests for NetShield AI workflows."""

def test_auth_authorization_dashboard(client, admin_headers, analyst_headers):
    # A: authenticated access to protected endpoints
    r = client.get("/auth/me", headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["role"] == "Admin"

    r = client.get("/users", headers=analyst_headers)
    assert r.status_code == 200

    r = client.post("/users", json={"name": "x", "email": "x@x.com", "password": "123456", "role": "Security Analyst"}, headers=analyst_headers)
    assert r.status_code == 403

    r = client.get("/users", headers=admin_headers)
    assert r.status_code == 200


def test_interface_discovery(client, analyst_headers):
    # B: interface discovery (capture requires admin+Npcap, not asserted here)
    r = client.get("/monitoring/interfaces", headers=analyst_headers)
    assert r.status_code == 200
    assert len(r.json()["interfaces"]) >= 1


def test_dataset_ml_alert_incident_flow(client, admin_headers):
    # C/D/E: dataset -> ML prediction -> alert -> incident
    r = client.post(
        "/ml/train",
        json={"file_name": "sample_flows.csv", "max_rows": 150},
        headers=admin_headers,
    )
    assert r.status_code == 201

    r = client.post(
        "/ml/predict",
        json={"file_name": "sample_flows.csv", "max_rows": 60, "generate_alerts": True},
        headers=admin_headers,
    )
    assert r.status_code == 200
    summary = r.json()
    assert summary["total"] == 60

    r = client.get("/alerts", headers=admin_headers)
    assert r.status_code == 200
    alerts = r.json()
    assert isinstance(alerts, list)

    # create incident linked to first alert if available
    alert_id = alerts[0]["id"] if alerts else None
    r = client.post(
        "/incidents",
        json={"title": "E2E incident", "severity": "high", "alert_id": alert_id},
        headers=admin_headers,
    )
    assert r.status_code == 201
    inc_id = r.json()["id"]

    r = client.patch(f"/incidents/{inc_id}", json={"status": "resolved"}, headers=admin_headers)
    assert r.status_code == 200
    assert r.json()["status"] == "resolved"


def test_audit_log_persistence(client, admin_headers):
    # G: user action creates audit record
    before = client.get("/audit-logs/count", headers=admin_headers).json()["count"]
    client.post("/teams", json={"team_name": "E2E Team"}, headers=admin_headers)
    after = client.get("/audit-logs/count", headers=admin_headers).json()["count"]
    assert after > before


def test_analytics_backend_to_api(client, admin_headers):
    # F: analytics endpoints return real aggregated data
    r = client.get("/analytics/summary", headers=admin_headers)
    assert r.status_code == 200
    body = r.json()
    assert "traffic" in body and "ml" in body
    assert isinstance(body["ml"]["models"], int)
