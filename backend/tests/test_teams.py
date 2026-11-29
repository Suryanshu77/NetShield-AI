import uuid


def _unique_name(prefix="Team"):
    return f"{prefix}-{uuid.uuid4().hex[:8]}"


def test_list_teams_shape(client, analyst_headers):
    res = client.get("/teams", headers=analyst_headers)
    assert res.status_code == 200
    teams = res.json()
    assert len(teams) >= 2
    alpha = next(t for t in teams if t["team_name"] == "Alpha")
    assert alpha["leader"] == "Rohit"
    assert "Rahul" in alpha["members"]
    assert isinstance(alpha["members"][0], str)
    assert any(m["name"] == "Rahul" for m in alpha["member_details"])


def test_create_team_full_cycle(client, admin_headers):
    users = client.get("/users", headers=admin_headers).json()
    leader = users[0]["id"]
    member = users[1]["id"]
    name = _unique_name("Cycle")

    res = client.post(
        "/teams",
        json={"team_name": name, "leader_id": leader, "member_ids": [member]},
        headers=admin_headers,
    )
    assert res.status_code == 201
    team = res.json()
    tid = team["id"]
    assert team["team_name"] == name
    assert team["leader_id"] == leader
    assert team["leader"] == users[0]["name"]
    assert users[1]["name"] in team["members"]
    assert users[0]["name"] in team["members"], "leader auto-added to members"

    res = client.put(
        f"/teams/{tid}",
        json={"team_name": name + "-renamed"},
        headers=admin_headers,
    )
    assert res.status_code == 200
    assert res.json()["team_name"] == name + "-renamed"

    res = client.put(f"/teams/{tid}", json={"member_ids": [member]}, headers=admin_headers)
    assert res.status_code == 200
    updated_members = res.json()["members"]
    assert users[1]["name"] in updated_members
    assert users[0]["name"] in updated_members, "leader invariant: leader stays a member"

    assert client.delete(f"/teams/{tid}", headers=admin_headers).status_code == 200
    remaining = client.get("/teams", headers=admin_headers).json()
    assert all(t["id"] != tid for t in remaining)


def test_duplicate_team_name_rejected(client, admin_headers):
    name = _unique_name("Dup")
    assert client.post("/teams", json={"team_name": name}, headers=admin_headers).status_code == 201
    res = client.post("/teams", json={"team_name": name}, headers=admin_headers)
    assert res.status_code == 409


def test_unknown_member_rejected(client, admin_headers):
    res = client.post(
        "/teams",
        json={"team_name": _unique_name("Bad"), "member_ids": [999999]},
        headers=admin_headers,
    )
    assert res.status_code == 422


def test_unknown_leader_rejected(client, admin_headers):
    res = client.post(
        "/teams",
        json={"team_name": _unique_name("BadLeader"), "leader_id": 999999},
        headers=admin_headers,
    )
    assert res.status_code == 422


def test_delete_missing_team(client, admin_headers):
    assert client.delete("/teams/999999", headers=admin_headers).status_code == 404


def test_create_team_is_audited(client, admin_headers):
    name = _unique_name("Audited")
    client.post("/teams", json={"team_name": name}, headers=admin_headers)
    logs = client.get("/audit-logs?limit=50", headers=admin_headers).json()
    assert any(name in e["action"] and e["category"] == "team_management" for e in logs)
