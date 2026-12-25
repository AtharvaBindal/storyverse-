"""Comprehensive automated tests for Storyverse V0.8: Story & Chapter Manager."""

from __future__ import annotations


def test_v08_story_chapter_scene_editor_and_transfer(client):
    uni = client.post("/api/universes", json={"name": "Starfall Saga"}).json()
    proj = client.post("/api/projects", json={"title": "Book One", "universe_id": uni["id"], "project_type": "Novel"}).json()
    part = client.post("/api/parts", json={"project_id": proj["id"], "title": "Arc One"}).json()
    ch_alive = client.post("/api/characters", json={"full_name": "Elena Vance", "universe_id": uni["id"], "status": "Alive"}).json()
    ch_dead = client.post("/api/characters", json={"full_name": "Ghost King", "universe_id": uni["id"], "status": "Deceased"}).json()
    loc = client.post("/api/locations", json={"name": "Glass Citadel", "location_type": "City", "universe_id": uni["id"]}).json()
    lore_dep = client.post("/api/lore", json={"name": "Old Flame Law", "category": "Universal Law", "universe_id": uni["id"], "canon_status": "Deprecated"}).json()
    ev = client.post("/api/events", json={"name": "Siege", "universe_id": uni["id"], "date_precision": "Disputed"}).json()

    # 1. Custom structure labels (Volume / Arc / Episode / Sequence)
    lbl = client.put(f"/api/projects/{proj['id']}/structure-labels", json={
        "book_label": "Volume", "part_label": "Arc", "chapter_label": "Episode", "scene_label": "Sequence",
    })
    assert lbl.status_code == 200
    assert lbl.json()["chapter_label"] == "Episode"

    # 2. Chapter creation with independent reading order & chronology
    ch1 = client.post("/api/chapters", json={
        "project_id": proj["id"], "part_id": part["id"], "title": "Ashes of Dawn",
        "status": "In Progress", "pov_mode": "Third Person Limited", "tense": "Past",
        "reading_order_num": 2.0, "chronology_label": "Year 401", "narrative_type": "Flashback", "is_nonlinear": True,
    }).json()
    ch2 = client.post("/api/chapters", json={
        "project_id": proj["id"], "title": "The Final Ember", "status": "Finalized", "reading_order_num": 1.0,
    }).json()

    # Reorder chapters
    assert client.post("/api/chapters/reorder", json={"ids": [ch2["id"], ch1["id"]]}).status_code == 200
    assert client.get(f"/api/chapters/{ch2['id']}").json()["chapter_number"] == 1

    # 3. Long prose draft + separate synopsis + optimistic concurrency autosave check
    long_prose = " ".join([f"Starlight sentence number {i} illuminates the cosmic spire." for i in range(1, 501)])
    saved = client.put(f"/api/chapters/{ch1['id']}/content", json={
        "synopsis": "Short separate synopsis.",
        "prose_html": f"<p>{long_prose}</p>",
        "prose_text": long_prose,
        "author_notes": "Keep tone tense.",
        "continuity_notes": "Check timeline.",
        "expected_version_seq": ch1["version_seq"],
    })
    assert saved.status_code == 200
    saved_data = saved.json()
    assert saved_data["word_count"] == 4000
    assert saved_data["version_seq"] == 2

    # Stale expected_version_seq MUST return 409 Conflict instead of overwriting
    conflict = client.put(f"/api/chapters/{ch1['id']}/content", json={
        "prose_text": "stale overwrite", "expected_version_seq": 1,
    })
    assert conflict.status_code == 409

    # Treatment remains completely separate from prose & synopsis
    tr = client.put(f"/api/chapters/{ch1['id']}/treatment", json={
        "one_paragraph_outline": "One-para outline",
        "detailed_treatment": "Detailed multi-beat plan.",
        "setup_payoff": "Key planted here.",
    })
    assert tr.status_code == 200
    assert client.get(f"/api/chapters/{ch1['id']}").json()["content"]["synopsis"] == "Short separate synopsis."
    assert client.get(f"/api/chapters/{ch1['id']}").json()["treatment"]["setup_payoff"] == "Key planted here."

    # 4. Scenes: create, multiple participants, split, combine, duplicate, reorder
    sc1 = client.post(f"/api/chapters/{ch1['id']}/scenes", json={
        "title": "Opening Gate", "location_id": loc["id"], "event_id": ev["id"],
        "pov_character_id": ch_alive["id"], "chronology_type": "Flashback",
        "draft_text": "First half of the scene. Second half of the scene.",
    }).json()
    assert client.post(f"/api/scenes/{sc1['id']}/participants", json={"character_id": ch_alive["id"], "role": "Main Participant"}).status_code == 201
    assert client.post(f"/api/scenes/{sc1['id']}/participants", json={"character_id": ch_dead["id"], "role": "Antagonist"}).status_code == 201

    sc_dup = client.post(f"/api/scenes/{sc1['id']}/duplicate").json()
    assert "Copy" in sc_dup["title"]
    split_res = client.post(f"/api/scenes/{sc1['id']}/split", json={"new_title": "Gate Part 2"}).json()
    assert len(split_res) == 2
    combined = client.post(f"/api/scenes/{split_res[0]['id']}/combine", json={"other_scene_id": split_res[1]["id"]}).json()
    assert "First half" in combined["draft_text"] and "Second half" in combined["draft_text"]

    # 5. Revisions, Alternate Drafts, Compare & Safe Restore
    rev1 = client.post("/api/revisions", json={"scope_type": "chapter", "scope_id": ch1["id"], "revision_label": "Draft 1"}).json()
    client.put(f"/api/chapters/{ch1['id']}/content", json={"prose_text": "Completely rewritten alternate version."})
    rev2 = client.post("/api/revisions", json={"scope_type": "chapter", "scope_id": ch1["id"], "revision_label": "Alt Draft", "is_alternate_draft": True}).json()
    cmp_r = client.get(f"/api/revisions/compare?a={rev1['id']}&b={rev2['id']}").json()
    assert cmp_r["word_delta"] < 0
    assert client.post(f"/api/revisions/{rev1['id']}/restore").status_code == 200
    assert client.get(f"/api/chapters/{ch1['id']}").json()["word_count"] == 4000

    # 6. Continuity Preview detects deceased character present, deprecated lore, disputed event, missing nonlinear time
    client.post("/api/story-links", json={"scope_type": "chapter", "scope_id": ch1["id"], "entity_type": "lore", "entity_id": lore_dep["id"]})
    cont = client.get(f"/api/chapters/{ch1['id']}/continuity").json()
    codes = {w["code"] for w in cont["warnings"]}
    assert "DECEASED_CHARACTER_PRESENT" in codes
    assert "DEPRECATED_OR_NONCANON_LORE" in codes
    assert "DISPUTED_EVENT_DATE" in codes
    assert "NONLINEAR_MISSING_TIME" in codes

    # 7. TXT/MD import preview + duplicate detection + commit + export
    pv = client.post("/api/chapters/import-text", json={
        "project_id": proj["id"], "filename": "ashes.md", "content": "# Ashes of Dawn\n\nBody text.", "commit": False,
    }).json()
    assert pv["is_duplicate"] is True
    imp_ch = client.post("/api/chapters/import-text", json={
        "project_id": proj["id"], "filename": "epilogue.md", "content": "# Epilogue\n\nFinal words under stars.", "commit": True,
    }).json()
    assert imp_ch["imported"] is True
    assert client.get(f"/api/chapters/{ch1['id']}/export").status_code == 200
    assert client.get(f"/api/projects/{proj['id']}/export-manuscript").status_code == 200

    # 8. Progress Dashboard & schema_version 8 JSON Export/Import
    prog = client.get(f"/api/story-progress?project_id={proj['id']}").json()
    assert prog["total_chapters"] == 3
    assert prog["total_words"] >= 4000
    exported = client.get("/api/data/export").json()
    assert exported["schema_version"] == 8
    assert len(exported["chapters"]) == 3
    imp_all = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "skip"})
    assert imp_all.status_code == 200
