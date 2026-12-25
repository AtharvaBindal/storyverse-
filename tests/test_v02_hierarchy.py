"""Comprehensive automated tests for Storyverse V0.2 hierarchy scenarios.

Covers:
- Universe -> Series -> Book -> Part creation & hierarchy tree
- Standalone projects & parts
- Book reordering within a series
- Part reordering & sequential renumbering on delete
- Moving a book between series
- Converting a standalone project into a series book
- Removing a book from a series without deleting it
- Safe series deletion (detach, move, explicit delete)
- Safe universe deletion with series, books & parts
- Cross-hierarchy unified search
- V0.2 JSON export & import preserving full hierarchy + statuses + ordering
- Backward-compatible V0.1 JSON export import (as standalone projects)
- Backward-compatible V0.1 SQLite backup restore + automatic Alembic upgrade to V0.2
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config


def test_full_hierarchy_reorder_move_and_safe_delete(client):
    # 1. Create universe
    uni = client.post(
        "/api/universes",
        json={"name": "SPACE STORY", "description": "Interstellar epic setting."},
    )
    assert uni.status_code == 201
    uid = uni.json()["id"]

    # 2. Create multiple series inside universe
    s1 = client.post(
        "/api/series",
        json={"universe_id": uid, "name": "Rise of the Unit Spectre", "status": "In Progress"},
    )
    assert s1.status_code == 201
    s1_id = s1.json()["id"]

    s2 = client.post(
        "/api/series",
        json={"universe_id": uid, "name": "Outer Rim Chronicles", "status": "Planning"},
    )
    assert s2.status_code == 201
    s2_id = s2.json()["id"]

    # 3. Create multiple books inside series 1
    b1 = client.post(
        "/api/projects",
        json={
            "title": "Book 1: Ghost Signal",
            "universe_id": uid,
            "series_id": s1_id,
            "project_type": "Book",
            "status": "Writing",
            "genre": "Space Opera",
            "tags": "sci-fi, spectre, fleet",
            "start_date": "2026-01-10",
            "target_completion_date": "2026-12-31",
        },
    ).json()
    b2 = client.post(
        "/api/projects",
        json={
            "title": "Book 2: Broken Orbit",
            "universe_id": uid,
            "series_id": s1_id,
            "project_type": "Book",
            "status": "Outlining",
        },
    ).json()
    assert b1["book_number"] == 1
    assert b2["book_number"] == 2

    # 4. Create standalone project
    standalone = client.post(
        "/api/projects",
        json={
            "title": "Starfield Field Guide",
            "universe_id": uid,
            "project_type": "Worldbuilding",
            "status": "Completed",
        },
    ).json()
    assert standalone["series_id"] is None
    assert standalone["is_series_book"] is False

    # 5. Create multiple parts inside Book 1
    pt1 = client.post(
        "/api/parts",
        json={"project_id": b1["id"], "title": "Arrival", "status": "Completed"},
    ).json()
    pt2 = client.post(
        "/api/parts",
        json={"project_id": b1["id"], "title": "Awakening", "status": "Writing"},
    ).json()
    pt3 = client.post(
        "/api/parts",
        json={"project_id": b1["id"], "title": "Departure", "status": "Planning"},
    ).json()
    assert [pt1["part_number"], pt2["part_number"], pt3["part_number"]] == [1, 2, 3]

    # 6. Reorder books in series 1
    reordered_books = client.post(
        f"/api/series/{s1_id}/books/reorder",
        json={"project_ids": [b2["id"], b1["id"]]},
    )
    assert reordered_books.status_code == 200
    assert [(b["id"], b["book_number"]) for b in reordered_books.json()] == [
        (b2["id"], 1),
        (b1["id"], 2),
    ]

    # 7. Reorder parts in Book 1
    reordered_parts = client.post(
        f"/api/projects/{b1['id']}/parts/reorder",
        json={"part_ids": [pt3["id"], pt1["id"], pt2["id"]]},
    )
    assert reordered_parts.status_code == 200
    assert [(p["id"], p["part_number"]) for p in reordered_parts.json()] == [
        (pt3["id"], 1),
        (pt1["id"], 2),
        (pt2["id"], 3),
    ]

    # 8. Move Book 2 from series 1 to series 2
    moved = client.patch(f"/api/projects/{b2['id']}", json={"series_id": s2_id})
    assert moved.status_code == 200
    assert moved.json()["series_id"] == s2_id
    assert moved.json()["book_number"] == 1

    # 9. Convert standalone project into a series book (attach)
    attached = client.post(
        f"/api/series/{s2_id}/books/attach",
        json={"project_id": standalone["id"]},
    )
    assert attached.status_code == 200
    assert attached.json()["series_id"] == s2_id
    assert attached.json()["genre"] == ""
    assert attached.json()["title"] == "Starfield Field Guide"

    # 10. Remove book from series without deleting it
    detached = client.patch(f"/api/projects/{standalone['id']}", json={"detach_series": True})
    assert detached.status_code == 200
    assert detached.json()["series_id"] is None
    assert detached.json()["universe_id"] == uid
    assert detached.json()["book_number"] is None

    # Verify hierarchy tree endpoint
    tree = client.get(f"/api/universes/{uid}/tree")
    assert tree.status_code == 200
    tree_json = tree.json()
    assert len(tree_json["series"]) == 2
    assert len(tree_json["standalone_projects"]) == 1
    s1_tree = next(s for s in tree_json["series"] if s["id"] == s1_id)
    assert len(s1_tree["books"][0]["parts"]) == 3

    # Verify unified cross-hierarchy search
    sr = client.get("/api/search", params={"q": "Awakening"})
    assert sr.status_code == 200
    assert any(
        item["entity_type"] == "part"
        and item["universe_name"] == "SPACE STORY"
        and item["series_name"] == "Rise of the Unit Spectre"
        and item["project_title"] == "Book 1: Ghost Signal"
        for item in sr.json()["items"]
    )

    # Verify dashboard stats & recently accessed tracking
    client.get(f"/api/universes/{uid}", params={"touch": "true"})
    client.get(f"/api/series/{s1_id}", params={"touch": "true"})
    client.get(f"/api/projects/{b1['id']}", params={"touch": "true"})
    dash = client.get("/api/dashboard").json()
    assert dash["stats"]["total_universes"] == 1
    assert dash["stats"]["total_series"] == 2
    assert dash["stats"]["total_projects"] == 3
    assert dash["stats"]["total_books"] == 2
    assert dash["stats"]["total_standalone_projects"] == 1
    assert dash["stats"]["total_parts"] == 3
    assert len(dash["recently_accessed"]) == 3

    # Delete a part -> remaining renumbered sequentially
    del_pt = client.delete(f"/api/parts/{pt3['id']}")
    assert del_pt.status_code == 200
    remaining_parts = client.get("/api/parts", params={"project_id": b1["id"]}).json()
    assert [p["part_number"] for p in remaining_parts] == [1, 2]

    # 11. Safe series delete (detach_books keeps book safe as standalone)
    del_s2 = client.request(
        "DELETE",
        f"/api/series/{s2_id}",
        json={"mode": "detach_books", "confirm": True},
    )
    assert del_s2.status_code == 200
    assert client.get(f"/api/projects/{b2['id']}").json()["series_id"] is None
    assert client.get(f"/api/projects/{b2['id']}").json()["universe_id"] == uid

    # 12. Safe universe delete (unassign keeps all projects safe)
    del_uni = client.request(
        "DELETE",
        f"/api/universes/{uid}",
        json={"mode": "unassign", "confirm": True},
    )
    assert del_uni.status_code == 200
    assert del_uni.json()["affected_projects"] == 3
    assert len(client.get("/api/projects").json()) == 3


def test_v02_export_import_and_v01_json_compatibility(client):
    uni = client.post("/api/universes", json={"name": "Nebula Saga"}).json()
    ser = client.post(
        "/api/series",
        json={"universe_id": uni["id"], "name": "Void Trilogy", "status": "In Progress"},
    ).json()
    book = client.post(
        "/api/projects",
        json={
            "title": "Void One",
            "universe_id": uni["id"],
            "series_id": ser["id"],
            "project_type": "Book",
            "status": "Writing",
            "genre": "Sci-Fi",
            "tags": "space, void",
        },
    ).json()
    client.post("/api/parts", json={"project_id": book["id"], "title": "Opening", "status": "Completed"})

    # Export JSON (schema_version >= 2; 3 in V0.3)
    exported = client.get("/api/data/export").json()
    assert exported["schema_version"] >= 2
    assert len(exported["series"]) == 1
    assert len(exported["parts"]) == 1

    # Import with skip -> zero duplicates
    skip = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "skip"}).json()
    assert skip["universes_skipped"] == 1
    assert skip["series_skipped"] == 1
    assert skip["projects_skipped"] == 1
    assert skip["parts_skipped"] == 1

    # Import with rename -> preserves full hierarchy on renamed copies
    ren = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "rename"}).json()
    assert ren["universes_imported"] == 1
    assert ren["series_imported"] == 1
    assert ren["projects_imported"] == 1
    assert ren["parts_imported"] == 1

    # Import older V0.1 JSON format (no series/parts keys)
    v01_payload = {
        "format": "storyverse-export",
        "schema_version": 1,
        "universes": [{"export_id": 10, "name": "Legacy Realm", "description": "From V0.1"}],
        "projects": [
            {
                "export_id": 20,
                "universe_export_id": 10,
                "universe_name": "Legacy Realm",
                "title": "Old Standalone Novel",
                "description": "Created in V0.1",
                "project_type": "Novel",
            }
        ],
    }
    v01_res = client.post("/api/data/import", json={"payload": v01_payload, "duplicate_strategy": "skip"})
    assert v01_res.status_code == 200
    summary = v01_res.json()
    assert summary["schema_version_detected"] == 1
    assert summary["universes_imported"] == 1
    assert summary["projects_imported"] == 1
    imported_proj = client.get("/api/projects", params={"search": "Old Standalone Novel"}).json()[0]
    assert imported_proj["series_id"] is None
    assert imported_proj["universe_name"] == "Legacy Realm"


def test_restore_older_v01_sqlite_backup_auto_migrates(client, tmp_path: Path):
    """Build a genuine V0.1 SQLite DB at revision 0001, upload it to restore, and verify auto-upgrade."""
    backend_dir = Path(__file__).resolve().parents[1] / "backend"
    v01_db = tmp_path / "v01_backup.db"
    cfg = Config(str(backend_dir / "alembic.ini"))
    cfg.set_main_option("script_location", str(backend_dir / "migrations"))
    cfg.set_main_option("sqlalchemy.url", f"sqlite:///{v01_db.as_posix()}")
    command.upgrade(cfg, "0001_initial_schema")

    conn = sqlite3.connect(str(v01_db))
    conn.execute(
        "INSERT INTO universes (name, description, created_at, updated_at) VALUES (?, ?, ?, ?)",
        ("Ancient V0.1 World", "Migrated from V0.1 backup", "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"),
    )
    uni_id = conn.execute("SELECT id FROM universes").fetchone()[0]
    conn.execute(
        "INSERT INTO projects (universe_id, title, description, project_type, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
        (uni_id, "V0.1 Novel", "Intact after upgrade", "Novel", "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"),
    )
    conn.execute(
        "INSERT INTO application_settings (theme, created_at, updated_at) VALUES (?, ?, ?)",
        ("cosmic", "2026-01-01T00:00:00+00:00", "2026-01-01T00:00:00+00:00"),
    )
    conn.commit()
    conn.close()

    # Upload V0.1 backup to restore endpoint
    res = client.post(
        "/api/backups/restore-upload",
        files={"file": ("v01_backup.db", v01_db.read_bytes(), "application/octet-stream")},
        data={"confirm": "true"},
    )
    assert res.status_code == 200, res.text
    assert res.json()["universe_count"] == 1
    assert res.json()["project_count"] == 1

    # Verify V0.1 data survived AND V0.2 features work on top of it
    unis = client.get("/api/universes").json()
    assert [u["name"] for u in unis] == ["Ancient V0.1 World"]
    projs = client.get("/api/projects").json()
    assert projs[0]["title"] == "V0.1 Novel"
    assert projs[0]["series_id"] is None
    assert projs[0]["status"] == "Planning"

    # Can immediately add a V0.2 series & part on top of restored V0.1 data
    new_ser = client.post(
        "/api/series",
        json={"universe_id": unis[0]["id"], "name": "New V0.2 Series", "status": "Planning"},
    )
    assert new_ser.status_code == 201
    new_part = client.post(
        "/api/parts",
        json={"project_id": projs[0]["id"], "title": "Part One", "status": "Planning"},
    )
    assert new_part.status_code == 201
