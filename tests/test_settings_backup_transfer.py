"""Automated tests for Settings, safe SQLite backup/restore, and JSON export/import."""

from __future__ import annotations


def test_settings_theme_persistence(client):
    initial = client.get("/api/settings")
    assert initial.status_code == 200
    assert initial.json()["settings"]["theme"] == "cosmic"
    assert initial.json()["info"]["database_exists"] is True

    updated = client.patch("/api/settings", json={"theme": "nebula"})
    assert updated.status_code == 200
    assert updated.json()["theme"] == "nebula"

    invalid = client.patch("/api/settings", json={"theme": "rainbow"})
    assert invalid.status_code == 422

    check = client.get("/api/settings").json()
    assert check["settings"]["theme"] == "nebula"


def test_backup_and_restore_cycle_with_safety_backup(client):
    # Create initial data and take a backup
    uni = client.post("/api/universes", json={"name": "Original World"}).json()
    client.post(
        "/api/projects",
        json={"title": "Chapter Archive", "universe_id": uni["id"], "project_type": "Novel"},
    )

    backup_res = client.post("/api/backups", json={})
    assert backup_res.status_code == 200
    backup_filename = backup_res.json()["backup"]["filename"]

    # Confirm backup appears in list and can be downloaded
    listed = client.get("/api/backups").json()
    assert any(b["filename"] == backup_filename for b in listed)
    dl = client.get(f"/api/backups/{backup_filename}/download")
    assert dl.status_code == 200
    assert dl.content[:16] == b"SQLite format 3\x00"

    # Mutate database after backup
    client.post("/api/universes", json={"name": "Temporary Mistake"})
    assert len(client.get("/api/universes").json()) == 2

    # Reject corrupted uploaded backup
    bad_upload = client.post(
        "/api/backups/restore-upload",
        files={"file": ("broken.db", b"not a sqlite database", "application/octet-stream")},
        data={"confirm": "true"},
    )
    assert bad_upload.status_code == 400
    assert len(client.get("/api/universes").json()) == 2

    # Restore from the valid backup
    restore_res = client.post(
        "/api/backups/restore",
        json={"filename": backup_filename, "confirm": True},
    )
    assert restore_res.status_code == 200
    data = restore_res.json()
    assert data["safety_backup"]["filename"].startswith("pre_restore_safety_")

    # Verify database rolled back cleanly
    names = [u["name"] for u in client.get("/api/universes").json()]
    assert names == ["Original World"]


def test_json_export_and_duplicate_safe_import(client):
    uni = client.post(
        "/api/universes",
        json={"name": "Mythos", "description": "Ancient star gods."},
    ).json()
    client.post(
        "/api/projects",
        json={"title": "Echoes", "universe_id": uni["id"], "project_type": "Novel"},
    )

    exported = client.get("/api/data/export")
    assert exported.status_code == 200
    payload = exported.json()
    assert payload["format"] == "storyverse-export"
    assert len(payload["universes"]) == 1
    assert len(payload["projects"]) == 1

    # Import with skip strategy -> no duplicates created
    skip_res = client.post(
        "/api/data/import",
        json={"payload": payload, "duplicate_strategy": "skip"},
    )
    assert skip_res.status_code == 200
    assert skip_res.json()["universes_skipped"] == 1
    assert skip_res.json()["projects_skipped"] == 1
    assert len(client.get("/api/universes").json()) == 1

    # Import with rename strategy -> safely creates renamed copies
    rename_res = client.post(
        "/api/data/import",
        json={"payload": payload, "duplicate_strategy": "rename"},
    )
    assert rename_res.status_code == 200
    assert rename_res.json()["universes_imported"] == 1
    assert rename_res.json()["universes_renamed"] == 1
    assert rename_res.json()["projects_imported"] == 1
    assert len(client.get("/api/universes").json()) == 2
    assert len(client.get("/api/projects").json()) == 2

    # Invalid JSON payload rejected cleanly
    invalid_res = client.post(
        "/api/data/import",
        json={"payload": {"format": "wrong-format"}, "duplicate_strategy": "skip"},
    )
    assert invalid_res.status_code == 400
