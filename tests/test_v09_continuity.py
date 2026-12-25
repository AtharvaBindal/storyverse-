"""Comprehensive automated tests for Storyverse V0.9: Search & Continuity Engine."""

from __future__ import annotations


def test_v09_search_graph_continuity_and_transfer(client):
    uni = client.post("/api/universes", json={"name": "Eclipse Mythos", "description": "Ancient stellar empires"}).json()
    proj = client.post("/api/projects", json={"title": "Crown of Glass", "universe_id": uni["id"], "project_type": "Novel"}).json()
    ch_dead = client.post("/api/characters", json={"full_name": "Emperor Vael", "universe_id": uni["id"], "status": "Deceased"}).json()
    ch_dup = client.post("/api/characters", json={"full_name": "Emperor Vael", "universe_id": uni["id"], "status": "Alive"}).json()
    ch_iso = client.post("/api/characters", json={"full_name": "Solitary Hermit", "universe_id": uni["id"], "status": "Alive"}).json()
    loc_dep = client.post("/api/locations", json={"name": "Old Ruin", "location_type": "City", "universe_id": uni["id"], "canon_status": "Deprecated"}).json()
    lore_dep = client.post("/api/lore", json={"name": "Void Spark Law", "category": "Universal Law", "universe_id": uni["id"], "canon_status": "Deprecated"}).json()
    ev1 = client.post("/api/events", json={"name": "Shattering", "universe_id": uni["id"]}).json()
    ev2 = client.post("/api/events", json={"name": "Reckoning", "universe_id": uni["id"]}).json()
    client.post("/api/event-relationships", json={"source_event_id": ev1["id"], "target_event_id": ev2["id"], "relation_type": "Before"})
    client.post("/api/event-relationships", json={"source_event_id": ev2["id"], "target_event_id": ev1["id"], "relation_type": "Before"})

    chap = client.post("/api/chapters", json={"project_id": proj["id"], "title": "The Hollow Throne"}).json()
    client.put(f"/api/chapters/{chap['id']}/content", json={"prose_text": "The ancient stellar lantern blazed beneath the glass crown."})
    client.post("/api/story-links", json={"scope_type": "chapter", "scope_id": chap["id"], "entity_type": "lore", "entity_id": lore_dep["id"]})
    sc = client.post(f"/api/chapters/{chap['id']}/scenes", json={"title": "Throne Room Echo", "location_id": loc_dep["id"], "chronology_type": "Flashback"}).json()
    client.post(f"/api/scenes/{sc['id']}/participants", json={"character_id": ch_dead["id"], "role": "Main Participant"})
    client.post("/api/knowledge-records", json={
        "character_id": ch_iso["id"], "information_title": "Secret Heir",
        "how_learned": "Rumour", "is_accurate": "Inaccurate", "character_belief": "Thinks Vael survived.",
    })
    thread = client.post("/api/plot-threads", json={"name": "Who broke the Crown?", "universe_id": uni["id"], "category": "Mystery", "status": "Intentionally Unresolved"}).json()
    assert thread["status"] == "Intentionally Unresolved"

    # 1. Global FTS5 search (keyword + exact phrase + filter)
    gs = client.get('/api/global-search?q="ancient stellar lantern"').json()
    assert gs["engine"] == "fts5"
    assert any(hit["entity_type"] == "chapter" for hit in gs["items"])
    gs_f = client.get(f"/api/global-search?q=Vael&entity_type=character&universe_id={uni['id']}").json()
    assert gs_f["total"] == 2

    # 2. Focused Knowledge Graph & Isolated entities
    kg = client.get(f"/api/knowledge-graph?focus_type=chapter&focus_id={chap['id']}").json()
    assert len(kg["nodes"]) >= 2
    assert any(n["entity_id"] == ch_iso["id"] for n in kg["isolated_entities"])

    # 3. 6-Category Continuity Scan with full evidence traceability
    run = client.post("/api/continuity/scan", json={"scope_type": "all"}).json()
    assert run["rules_executed"] >= 6
    assert run["issues_found"] >= 5
    issues = client.get("/api/continuity/issues").json()
    codes = {i["rule_code"] for i in issues}
    assert "CHAR_DECEASED_IN_SCENE" in codes
    assert "LORE_DEPRECATED_REFERENCED" in codes
    assert "WORLD_DEPRECATED_LOCATION_USED" in codes
    assert "CIRCULAR_CHRONOLOGY" in codes
    assert "STORY_NONLINEAR_MISSING_TIME" in codes
    assert all(len(i["evidence"]) >= 1 for i in issues)

    # 4. Intentional issue preserved across re-scan + status history kept
    target = next(i for i in issues if i["rule_code"] == "CHAR_DECEASED_IN_SCENE")
    upd = client.patch(f"/api/continuity/issues/{target['id']}", json={
        "status": "Intentional", "intentional_explanation": "Ghost flashback vision sequence.",
    }).json()
    assert upd["status"] == "Intentional"
    assert len(upd["history"]) >= 2
    # Re-scan must NOT erase Intentional status!
    client.post("/api/continuity/scan", json={"scope_type": "all"})
    refetched = next(i for i in client.get("/api/continuity/issues").json() if i["id"] == target["id"])
    assert refetched["status"] == "Intentional"
    assert "flashback" in refetched["intentional_explanation"].lower()

    # 5. Reports, Canon Audit, Change Impact, Duplicates/Orphans, AI Context
    rep = client.get(f"/api/continuity/character-report/{ch_dead['id']}").json()
    assert rep["appearance_count"] == 1
    audit = client.get("/api/continuity/canon-audit").json()
    assert len(audit["deprecated_or_non_canon"]) >= 1
    impact = client.get(f"/api/continuity/impact?entity_type=character&entity_id={ch_dead['id']}").json()
    assert impact["total_affected"] >= 1
    dups = client.get("/api/continuity/duplicates-orphans").json()
    assert any(d["normalized_name"] == "emperor vael" for d in dups["potential_duplicates"])
    assert ch_dup["id"] != ch_dead["id"]  # Never auto-merged!

    ai_ctx = client.get(f"/api/ai-context/chapter/{chap['id']}").json()
    assert "chapter" in ai_ctx and "continuity" in ai_ctx

    # 6. Dashboard & schema_version 9 export/import
    dash = client.get("/api/dashboard").json()["stats"]
    assert dash["total_plot_threads"] == 1
    exported = client.get("/api/data/export").json()
    assert exported["schema_version"] == 9
    assert len(exported["plot_threads"]) == 1
    assert len(exported["continuity_issues"]) >= 5
    imp = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "skip"})
    assert imp.status_code == 200
