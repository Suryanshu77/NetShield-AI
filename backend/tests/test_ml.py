"""Tests for ML, alerts, incidents and analytics endpoints."""

import pytest


def test_ml_models_list_requires_auth(client):
    assert client.get("/ml/models").status_code == 401


def test_ml_train_and_predict(client, admin_headers):
    res = client.post(
        "/ml/train",
        json={"file_name": "sample_flows.csv", "max_rows": 120},
        headers=admin_headers,
    )
    assert res.status_code == 201, res.text
    run = res.json()
    assert run["status"] == "completed"
    assert run["model_id"] is not None

    res = client.post(
        "/ml/predict",
        json={"file_name": "sample_flows.csv", "max_rows": 40, "generate_alerts": True},
        headers=admin_headers,
    )
    assert res.status_code == 200, res.text
    summary = res.json()
    assert summary["total"] == 40
    assert summary["anomalies"] >= 0
    assert "by_attack" in summary

    res = client.get("/ml/models", headers=admin_headers)
    assert res.status_code == 200
    assert len(res.json()) >= 1

    res = client.get("/ml/predictions?limit=5", headers=admin_headers)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_alerts_listed_after_predict(client, admin_headers):
    client.post(
        "/ml/predict",
        json={"file_name": "sample_flows.csv", "max_rows": 60, "generate_alerts": True},
        headers=admin_headers,
    )
    res = client.get("/alerts", headers=admin_headers)
    assert res.status_code == 200
    assert isinstance(res.json(), list)


def test_incidents_crud(client, admin_headers):
    res = client.post("/incidents", json={"title": "Test incident", "severity": "high"}, headers=admin_headers)
    assert res.status_code == 201
    inc_id = res.json()["id"]

    res = client.patch(f"/incidents/{inc_id}", json={"status": "investigating"}, headers=admin_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "investigating"

    res = client.get("/incidents", headers=admin_headers)
    assert res.status_code == 200
    assert any(i["id"] == inc_id for i in res.json())


def test_analytics_summary(client, admin_headers):
    res = client.get("/analytics/summary", headers=admin_headers)
    assert res.status_code == 200
    body = res.json()
    assert "traffic" in body and "ml" in body
    assert "models" in body["ml"]

    res = client.get("/analytics/risk-distribution", headers=admin_headers)
    assert res.status_code == 200
    assert isinstance(res.json(), dict)
