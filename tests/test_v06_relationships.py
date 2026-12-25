"""Comprehensive automated tests for Storyverse V0.6: Relationships & Bloodlines.

Covers directed & mutual relationships, reverse labels without duplicate rows,
complex family trees with multiple parents, circular ancestry rejection,
bloodlines, independent branches, extinction -> resurrection -> transcendence
events, inherited traits with explicit (never auto-assigned) expression,
relationship history, Character Studio integration, search, dashboard stats,
and V0.6 JSON export/import round-trip.
"""

from __future__ import annotations


def test_v06_relationships_family_bloodlines_and_transfer(client):
    # Setup universe, project, lore power system, and characters
    uni = client.post("/api/universes", json={"name": "Aether Realm", "description": "Lineage test"}).json()
    proj = client.post("/api/projects", json={"title": "Book One", "universe_id": uni["id"], "project_type": "Novel"}).json()
    power = client.post("/api/lore", json={"name": "Starfire Resonance", "category": "Power System", "universe_id": uni["id"]}).json()

    def mk_char(name: str):
        r = client.post("/api/characters", json={"full_name": name, "universe_id": uni["id"]})
        assert r.status_code == 201
        return r.json()

    grandparent = mk_char("Elder Orion")
    parent_a = mk_char("Lyra Vance")
    parent_b = mk_char("Kaelen Storm")
    adoptive = mk_char("Mentor Sol")
    child = mk_char("Mira Vance")
    half_sib = mk_char("Juno Vance")

    # 1. Preset & custom relationship types
    types = client.get("/api/relationship-types").json()
    assert any(t["name"] == "Parent" and t["reverse_name"] == "Child" for t in types)
    ctype = client.post("/api/relationship-types", json={
        "name": "Oath-Bound", "reverse_name": "Oath-Liege", "category": "Political", "is_bidirectional": False,
    })
    assert ctype.status_code == 201

    # 2. Directed relationship & reverse label without duplicate reciprocal row
    rel_p = client.post("/api/relationships", json={
        "source_character_id": parent_a["id"],
        "target_character_id": child["id"],
        "relationship_type": "Parent",
        "lineage_kind": "Biological",
        "description": "Biological mother",
    })
    assert rel_p.status_code == 201
    rel_p_data = rel_p.json()
    assert rel_p_data["reverse_label"] == "Child"
    assert rel_p_data["is_mutual"] is False

    # Reject duplicate reciprocal (child -> Child -> parent_a)
    dup = client.post("/api/relationships", json={
        "source_character_id": child["id"],
        "target_character_id": parent_a["id"],
        "relationship_type": "Child",
    })
    assert dup.status_code == 400

    # Check Character Studio connections endpoint returns reverse label "Child" for Mira
    mira_conn = client.get(f"/api/characters/{child['id']}/connections").json()
    assert any(item["display_label"] == "Child" and item["other_character"]["id"] == parent_a["id"] for item in mira_conn["family"])

    # 3. Complex family tree: grandparent, second parent, adoptive parent, half-sibling
    assert client.post("/api/relationships", json={
        "source_character_id": grandparent["id"], "target_character_id": parent_a["id"],
        "relationship_type": "Parent", "lineage_kind": "Biological",
    }).status_code == 201
    assert client.post("/api/relationships", json={
        "source_character_id": parent_b["id"], "target_character_id": child["id"],
        "relationship_type": "Parent", "lineage_kind": "Biological",
    }).status_code == 201
    assert client.post("/api/relationships", json={
        "source_character_id": adoptive["id"], "target_character_id": child["id"],
        "relationship_type": "Adoptive Parent", "lineage_kind": "Adoptive",
    }).status_code == 201
    assert client.post("/api/relationships", json={
        "source_character_id": parent_a["id"], "target_character_id": half_sib["id"],
        "relationship_type": "Parent", "lineage_kind": "Biological",
    }).status_code == 201

    # 4. Circular ancestry prevention (child cannot become Parent of grandparent)
    cycle = client.post("/api/relationships", json={
        "source_character_id": child["id"], "target_character_id": grandparent["id"],
        "relationship_type": "Parent", "lineage_kind": "Biological",
    })
    assert cycle.status_code == 400
    assert "circular" in cycle.json()["detail"].lower()

    # Family tree check
    ft = client.get(f"/api/characters/{child['id']}/family-tree?max_generations=3").json()
    assert len(ft["parents"]) == 3
    assert any(gp["character"]["id"] == grandparent["id"] for gp in ft["grandparents"])
    assert any(s["character"]["id"] == half_sib["id"] and s["is_inferred_sibling"] for s in ft["siblings"])

    # 5. Relationship history
    rel_ment = client.post("/api/relationships", json={
        "source_character_id": adoptive["id"], "target_character_id": child["id"],
        "relationship_type": "Mentor", "is_mutual": False,
    }).json()
    hist = client.post(f"/api/relationships/{rel_ment['id']}/history", json={
        "title": "Schism at Dawn",
        "state_before": "Mentor / Student",
        "state_after": "Estranged",
        "project_id": proj["id"],
        "timeline_reference": "Year 401",
        "description": "Disagreement over the relic.",
    })
    assert hist.status_code == 201
    rel_detail = client.get(f"/api/relationships/{rel_ment['id']}").json()
    assert len(rel_detail["history"]) == 1
    assert rel_detail["history"][0]["project_title"] == "Book One"

    # 6. Bloodline, branches, extinction -> resurrection -> transcendence
    bl = client.post("/api/bloodlines", json={
        "name": "House Aetheris", "universe_id": uni["id"],
        "founding_ancestor_id": grandparent["id"], "status": "Active",
    }).json()
    br_main = client.post(f"/api/bloodlines/{bl['id']}/branches", json={
        "name": "Royal Branch", "status": "Active",
    }).json()
    br_lost = client.post(f"/api/bloodlines/{bl['id']}/branches", json={
        "name": "Lost Northern Branch", "parent_branch_id": br_main["id"], "status": "Active",
    }).json()
    assert br_lost["parent_branch_id"] == br_main["id"]

    # Members
    assert client.post(f"/api/bloodlines/{bl['id']}/members", json={
        "character_id": parent_a["id"], "branch_id": br_main["id"], "lineage_type": "Biological", "generation_label": "Gen 2",
    }).status_code == 201
    assert client.post(f"/api/bloodlines/{bl['id']}/members", json={
        "character_id": child["id"], "branch_id": br_lost["id"], "lineage_type": "Biological", "generation_label": "Gen 3", "is_confirmed": False,
    }).status_code == 201

    # Extinction -> Resurrection -> Transcendence events preserve history
    ev1 = client.post(f"/api/bloodlines/{bl['id']}/events", json={
        "event_type": "Extinction", "name": "Fall of the Spire",
        "status_before": "Active", "status_after": "Extinct", "apply_status_to_bloodline": True,
    }).json()
    assert ev1["status_after"] == "Extinct"
    assert client.get(f"/api/bloodlines/{bl['id']}").json()["status"] == "Extinct"

    ev2 = client.post(f"/api/bloodlines/{bl['id']}/events", json={
        "event_type": "Resurrection", "name": "Return of the Starfire",
        "status_after": "Resurrected", "apply_status_to_bloodline": True,
    }).json()
    ev3 = client.post(f"/api/bloodlines/{bl['id']}/events", json={
        "event_type": "Transcendence", "name": "Ascension Beyond Veil",
        "status_after": "Transcended", "apply_status_to_bloodline": True,
    }).json()
    assert ev2["event_type"] == "Resurrection"
    assert ev3["event_type"] == "Transcendence"

    bl_full = client.get(f"/api/bloodlines/{bl['id']}").json()
    assert bl_full["status"] == "Transcended"
    assert len(bl_full["events"]) == 3

    # 7. Inherited traits: NEVER auto-assigned to descendants
    tr = client.post("/api/inherited-traits", json={
        "name": "Starfire Eyes", "category": "Ability", "universe_id": uni["id"],
        "inheritance_conditions": "Manifests under astral eclipse",
        "known_exceptions": "Often dormant in third generation",
        "linked_lore_id": power["id"],
    }).json()
    assert client.post(f"/api/bloodlines/{bl['id']}/traits", json={
        "trait_id": tr["id"], "branch_id": br_main["id"],
    }).status_code == 201

    lineage = client.get(f"/api/bloodlines/{bl['id']}/lineage").json()
    assert all(len(m["expressions"]) == 0 for m in lineage["members"])

    # Explicitly record Dormant expression on child only
    expr = client.post(f"/api/characters/{child['id']}/trait-expressions", json={
        "trait_id": tr["id"], "bloodline_id": bl["id"], "expression_status": "Dormant",
    })
    assert expr.status_code == 201
    lineage2 = client.get(f"/api/bloodlines/{bl['id']}/lineage").json()
    m_child = next(m for m in lineage2["members"] if m["character"]["id"] == child["id"])
    m_parent = next(m for m in lineage2["members"] if m["character"]["id"] == parent_a["id"])
    assert m_child["expressions"][0]["expression_status"] == "Dormant"
    assert len(m_parent["expressions"]) == 0

    # 8. Search & Dashboard metrics
    hits = client.get("/api/relationships/search?q=Aetheris").json()
    assert any(h["entity_type"] == "bloodline" for h in hits)
    hits_tr = client.get("/api/relationships/search?q=Starfire").json()
    assert any(h["entity_type"] == "trait" for h in hits_tr)

    dash = client.get("/api/dashboard").json()["stats"]
    assert dash["total_relationships"] >= 6
    assert dash["total_family_connections"] >= 5
    assert dash["total_bloodlines"] == 1
    assert dash["total_bloodline_branches"] == 2

    # 9. Export & Import JSON (schema_version 6)
    exported = client.get("/api/data/export").json()
    assert exported["schema_version"] >= 6
    assert len(exported["character_relationships"]) >= 6
    assert len(exported["bloodlines"]) == 1
    assert len(exported["inherited_traits"]) == 1
    assert len(exported["character_trait_expressions"]) == 1

    # Re-import with skip strategy -> zero duplicate errors
    imp = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "skip"})
    assert imp.status_code == 200
    assert client.get("/api/dashboard").json()["stats"]["total_bloodlines"] == 1
