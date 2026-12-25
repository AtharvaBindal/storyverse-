"""Automated tests for Dashboard metrics and empty states."""

from __future__ import annotations


def test_dashboard_reflects_real_database_state(client):
    # Empty state — no fabricated numbers
    empty = client.get("/api/dashboard")
    assert empty.status_code == 200
    payload = empty.json()
    assert payload["stats"]["total_universes"] == 0
    assert payload["stats"]["total_projects"] == 0
    assert payload["stats"]["recently_updated_count"] == 0
    assert payload["stats"]["storage"]["measured"] is True
    assert payload["stats"]["storage"]["database_bytes"] > 0
    assert payload["recent_projects"] == []

    # Add real records
    uni = client.post("/api/universes", json={"name": "Vespera"}).json()
    client.post(
        "/api/projects",
        json={"title": "Glass Spire", "universe_id": uni["id"], "project_type": "Novel"},
    )
    client.post(
        "/api/projects",
        json={"title": "Orphan Tale", "universe_id": None, "project_type": "Short Story"},
    )

    populated = client.get("/api/dashboard").json()
    assert populated["stats"]["total_universes"] == 1
    assert populated["stats"]["total_projects"] == 2
    assert populated["stats"]["unassigned_projects"] == 1
    assert populated["stats"]["recently_updated_count"] == 2
    assert len(populated["recent_projects"]) == 2
