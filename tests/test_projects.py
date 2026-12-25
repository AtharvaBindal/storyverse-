"""Automated tests for Project CRUD, filtering, sorting, and validation."""

from __future__ import annotations


def test_project_crud_filters_and_sorting(client):
    uni = client.post("/api/universes", json={"name": "Solara"}).json()

    p1 = client.post(
        "/api/projects",
        json={
            "title": "Chronicles of Dawn",
            "description": "An epic trilogy.",
            "universe_id": uni["id"],
            "project_type": "Series",
        },
    )
    assert p1.status_code == 201
    p1_id = p1.json()["id"]

    p2 = client.post(
        "/api/projects",
        json={
            "title": "Atlas of Moons",
            "description": "Complete lore encyclopedia.",
            "universe_id": None,
            "project_type": "Worldbuilding",
        },
    )
    assert p2.status_code == 201

    # Reject invalid project type
    bad = client.post(
        "/api/projects",
        json={"title": "Invalid Type", "project_type": "Comic"},
    )
    assert bad.status_code == 422

    # Filter by universe
    by_uni = client.get("/api/projects", params={"universe_id": uni["id"]}).json()
    assert [p["title"] for p in by_uni] == ["Chronicles of Dawn"]

    # Filter unassigned only
    unassigned = client.get("/api/projects", params={"unassigned_only": "true"}).json()
    assert [p["title"] for p in unassigned] == ["Atlas of Moons"]

    # Filter by type
    by_type = client.get("/api/projects", params={"project_type": "Worldbuilding"}).json()
    assert [p["title"] for p in by_type] == ["Atlas of Moons"]

    # Sort A-Z
    sorted_az = client.get("/api/projects", params={"sort": "title_asc"}).json()
    assert [p["title"] for p in sorted_az] == ["Atlas of Moons", "Chronicles of Dawn"]

    # Update & unassign universe
    upd = client.patch(
        f"/api/projects/{p1_id}",
        json={"title": "Chronicles of Dusk", "unassign_universe": True, "project_type": "Novel"},
    )
    assert upd.status_code == 200
    assert upd.json()["title"] == "Chronicles of Dusk"
    assert upd.json()["universe_id"] is None
    assert upd.json()["project_type"] == "Novel"

    # Delete
    deleted = client.delete(f"/api/projects/{p1_id}")
    assert deleted.status_code == 200
    assert client.get(f"/api/projects/{p1_id}").status_code == 404
