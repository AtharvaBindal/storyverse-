"""Comprehensive automated tests for Storyverse V0.5 Lore Database & Canon Management."""

from __future__ import annotations


def test_lore_database_full_lifecycle(client):
    # Setup universe, character & location from V0.1–V0.4
    uni = client.post("/api/universes", json={"name": "Chronos Expanse"}).json()
    ch = client.post("/api/characters", json={"full_name": "Aris Thorne", "universe_id": uni["id"]}).json()
    loc = client.post("/api/locations", json={"name": "Obsidian Spire", "location_type": "Facility", "universe_id": uni["id"]}).json()

    # 1. Power System (defaults strictly to Unconfirmed — never auto-Confirmed!)
    ps = client.post(
        "/api/lore",
        json={
            "name": "Aether Resonance",
            "category": "Power System",
            "universe_id": uni["id"],
            "short_summary": "Channeling dimensional harmonics.",
            "details": {"power_source": "Aether Flux", "limitations": "Causes neural drift"},
            "tags": "magic, harmonics",
        },
    ).json()
    assert ps["canon_status"] == "Unconfirmed"
    assert ps["version_number"] == 1

    # 2. Technology
    tech = client.post(
        "/api/lore",
        json={"name": "Phase Drive", "category": "Technology", "universe_id": uni["id"], "details": {"tech_category": "Dimensional"}},
    ).json()

    # 3. Artifact + ownership history
    art = client.post(
        "/api/lore",
        json={"name": "Starlight Key", "category": "Artifact", "universe_id": uni["id"], "canon_status": "Provisional Canon"},
    ).json()
    ah1 = client.post(f"/api/lore/{art['id']}/artifact-history", json={"owner_label": "First Architects", "location_label": "Vault Zero", "era_reference": "First Age"})
    ah2 = client.post(f"/api/lore/{art['id']}/artifact-history", json={"owner_label": "Aris Thorne", "location_label": "Obsidian Spire", "era_reference": "Current Era"})
    assert ah1.status_code == 201 and ah2.status_code == 201
    assert len(client.get(f"/api/lore/{art['id']}").json()["artifact_history"]) == 2

    # 4. Faction
    fac = client.post("/api/lore", json={"name": "Dawn Syndicate", "category": "Faction", "universe_id": uni["id"]}).json()

    # 5 & 15. Conflicting Universal Laws with different scopes (never auto-resolved)
    law1 = client.post(
        "/api/lore",
        json={
            "name": "Causality Law — Core",
            "category": "Universal Law",
            "universe_id": uni["id"],
            "rule_scope": "Dimension",
            "rule_exceptions": "Does not apply inside Rift Pocket.",
            "rule_conflicts_note": "Conflicts with Rift Temporal Inversion.",
            "canon_status": "Confirmed Canon",
        },
    ).json()
    law2 = client.post(
        "/api/lore",
        json={
            "name": "Rift Temporal Inversion",
            "category": "Universal Law",
            "universe_id": uni["id"],
            "rule_scope": "Pocket Dimension",
            "canon_status": "Disputed",
        },
    ).json()

    # 6. Energy & Resource
    en = client.post("/api/lore", json={"name": "Aether Flux", "category": "Energy & Resource", "universe_id": uni["id"]}).json()

    # 7-8. Custom Lore Category with configurable fields
    cc = client.post(
        "/api/lore-categories",
        json={
            "name": "Prophecy",
            "description": "Unverified foretellings.",
            "field_definitions": [{"key": "oracle_source", "label": "Oracle Source", "type": "text"}],
        },
    )
    assert cc.status_code == 201
    prop = client.post(
        "/api/lore",
        json={"name": "The Seventh Eclipse", "category": "Prophecy", "universe_id": uni["id"], "canon_status": "Rumour", "details": {"oracle_source": "Blind Seer"}},
    ).json()
    assert prop["is_custom_category"] is True

    # 9-10. Change canon status & record reason (creates version snapshot)
    upd = client.patch(
        f"/api/lore/{ps['id']}",
        json={
            "canon_status": "Confirmed Canon",
            "canon_change_reason": "Finalized in Book 1 outline",
            "change_reason": "Promoted after outline review",
            "description": "Expanded canonical definition of Aether Resonance.",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["canon_status"] == "Confirmed Canon"
    assert upd.json()["version_number"] == 2

    # 11. Multiple source references
    r1 = client.post(f"/api/lore/{ps['id']}/references", json={"source_type": "Manual", "reference_label": "Author World Bible p.12", "canon_status": "Confirmed Canon"})
    r2 = client.post(f"/api/lore/{ps['id']}/references", json={"source_type": "Character", "source_record_id": ch["id"], "reference_label": "Aris Thorne Profile", "canon_status": "Unconfirmed"})
    assert r1.status_code == 201 and r2.status_code == 201

    # 12. Lore relationships + self-reference & duplicate prevention
    assert client.post(f"/api/lore/{ps['id']}/relationships", json={"target_lore_id": en["id"], "relation_type": "Requires"}).status_code == 200
    assert client.post(f"/api/lore/{ps['id']}/relationships", json={"target_lore_id": ps["id"], "relation_type": "Related To"}).status_code == 400
    assert client.post(f"/api/lore/{ps['id']}/relationships", json={"target_lore_id": en["id"], "relation_type": "Requires"}).status_code == 400
    assert client.post(f"/api/lore/{law1['id']}/relationships", json={"target_lore_id": law2["id"], "relation_type": "Conflicts With"}).status_code == 200

    # 13-14. Cross-module associations (Characters & Locations)
    assert client.post(f"/api/lore/{ps['id']}/associations", json={"entity_type": "character", "entity_id": ch["id"], "role_note": "Wielder"}).status_code == 201
    assert client.post(f"/api/lore/{art['id']}/associations", json={"entity_type": "location", "entity_id": loc["id"], "role_note": "Stored here"}).status_code == 201

    # 16-17. FTS5 search & canon status filter
    sr = client.get("/api/lore", params={"search": "harmonics"}).json()
    assert len(sr) == 1 and sr[0]["name"] == "Aether Resonance"
    confirmed = client.get("/api/lore", params={"canon_status": "Confirmed Canon"}).json()
    assert len(confirmed) == 2

    # 18-19. Inspect version history & restore older snapshot
    versions = client.get(f"/api/lore/{ps['id']}/versions").json()
    assert len(versions) == 2
    oldest = min(versions, key=lambda v: v["version_number"])
    restored = client.post(f"/api/lore/{ps['id']}/versions/{oldest['id']}/restore")
    assert restored.status_code == 200
    assert restored.json()["canon_status"] == "Unconfirmed"
    assert restored.json()["version_number"] == 3

    # Verify Dashboard real Lore & Canon statistics
    stats = client.get("/api/dashboard").json()["stats"]
    assert stats["total_lore"] == 8
    assert stats["power_systems"] == 1
    assert stats["technologies"] == 1
    assert stats["artifacts"] == 1
    assert stats["factions"] == 1
    assert stats["universal_laws"] == 2
    assert stats["confirmed_canon"] == 1
    assert stats["provisional_canon"] == 1

    # 20-21. Export V0.5 JSON & import cleanly with rename
    exported = client.get("/api/data/export").json()
    assert exported["schema_version"] == 5
    assert len(exported["lore_entries"]) == 8
    assert len(exported["lore_categories"]) == 1
    assert len(exported["lore_relationships"]) >= 2

    reimp = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "rename"}).json()
    assert reimp["lore_imported"] == 8
    assert len(client.get("/api/lore").json()) == 16
