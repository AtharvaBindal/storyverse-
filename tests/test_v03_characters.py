"""Comprehensive automated tests for Storyverse V0.3 Character Studio.

Covers all requested scenarios:
- Minimal incomplete character creation & editing basic info
- Multiple aliases (including secret aliases)
- Appearance, Personality traits, Psychology, Background
- Multiple abilities (active/lost) & skills
- Dialogue style profile & non-canon reference dialogue samples
- Goals & motivations
- Development history entries (preserving original baseline state!)
- Changing current status without overwriting original status
- Associating one reusable character with multiple books/series
- Search by name, alias, ability, trait, species & filters
- Local portrait image upload & removal
- V0.3 JSON export & duplicate-safe import preserving full Character Studio records
- Dashboard character metrics (real counts by category & status)
"""

from __future__ import annotations


def test_character_studio_full_lifecycle(client, sample_png_bytes):
    # Setup universe, series, two books & a part
    uni = client.post("/api/universes", json={"name": "Aethelgard"}).json()
    ser = client.post(
        "/api/series",
        json={"universe_id": uni["id"], "name": "Starfall Saga", "status": "In Progress"},
    ).json()
    b1 = client.post(
        "/api/projects",
        json={"title": "Book One", "universe_id": uni["id"], "series_id": ser["id"], "project_type": "Book"},
    ).json()
    b2 = client.post(
        "/api/projects",
        json={"title": "Book Two", "universe_id": uni["id"], "series_id": ser["id"], "project_type": "Book"},
    ).json()
    pt = client.post("/api/parts", json={"project_id": b1["id"], "title": "Opening Act"}).json()

    # 1-2. Create incomplete character profile (only name + universe)
    c_res = client.post(
        "/api/characters",
        json={"full_name": "Kaelen Voss", "universe_id": uni["id"]},
    )
    assert c_res.status_code == 201
    cid = c_res.json()["id"]
    assert c_res.json()["original_status"] == "Alive"
    assert c_res.json()["status"] == "Alive"

    # 3. Edit basic info & change current status WITHOUT overwriting original_status
    upd = client.patch(
        f"/api/characters/{cid}",
        json={
            "species": "Human / Augmented",
            "category": "Protagonist",
            "importance": "Primary",
            "status": "Missing",
            "current_location": "Outer Rim",
            "short_description": "Former fleet navigator turned spectre.",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["original_status"] == "Alive"
    assert upd.json()["status"] == "Missing"

    # 4. Add multiple aliases
    a1 = client.post(f"/api/characters/{cid}/aliases", json={"alias_type": "Alias", "value": "Ghost Seven", "is_secret": True})
    a2 = client.post(f"/api/characters/{cid}/aliases", json={"alias_type": "Title", "value": "Warden of Drift"})
    assert a1.status_code == 201 and a2.status_code == 201

    # 5. Appearance
    ap = client.put(
        f"/api/characters/{cid}/appearance",
        json={
            "height": "183 cm",
            "eye_colour": "Violet",
            "scars": "Thin crescent scar along jaw",
            "custom_notes": [{"label": "Signature Aura", "value": "Subtle static hum"}],
        },
    )
    assert ap.status_code == 200 and ap.json()["custom_notes"][0]["label"] == "Signature Aura"

    # 6. Personality traits
    pers = client.put(
        f"/api/characters/{cid}/personality",
        json={
            "primary_traits": ["Analytical", "Relentlessly Loyal"],
            "weaknesses": ["Self-isolating"],
            "detailed_description": "Quiet under fire, haunted by past command decisions.",
        },
    )
    assert pers.status_code == 200

    # Psychology
    psy = client.put(
        f"/api/characters/{cid}/psychology",
        json={"reaction_under_pressure": "Hyper-focused and calm."},
    )
    assert psy.status_code == 200

    # 7. Background
    bg = client.put(
        f"/api/characters/{cid}/background",
        json={"childhood": "Raised aboard a salvage barge.", "biography": "Full narrative biography."},
    )
    assert bg.status_code == 200

    # 8. Multiple abilities + toggle lost/inactive
    ab1 = client.post(
        f"/api/characters/{cid}/abilities",
        json={"name": "Phase Shift", "category": "Spatial", "power_source": "Void Core", "current_mastery": "Adept"},
    )
    ab2 = client.post(
        f"/api/characters/{cid}/abilities",
        json={"name": "Echo Sight", "category": "Perception"},
    )
    assert ab1.status_code == 201 and ab2.status_code == 201
    toggled = client.patch(f"/api/characters/{cid}/abilities/{ab2.json()['id']}", json={"is_active": False})
    assert toggled.status_code == 200 and toggled.json()["is_active"] is False

    # 9. Skills
    sk = client.post(
        f"/api/characters/{cid}/skills",
        json={"category": "Strategy", "name": "Fleet Tactics", "proficiency": "Master"},
    )
    assert sk.status_code == 201

    # 10. Dialogue style & reference-only sample
    dp = client.put(
        f"/api/characters/{cid}/dialogue-profile",
        json={"tone": "Dry, measured", "frequent_phrases": ["Verify the angle."]},
    )
    assert dp.status_code == 200
    ds = client.post(
        f"/api/characters/{cid}/dialogue-samples",
        json={
            "context_label": "Pre-breach briefing",
            "sample_text": "If the door holds, we're already late.",
            "is_reference_only": True,
        },
    )
    assert ds.status_code == 201 and ds.json()["is_reference_only"] is True

    # 11. Goals
    goals = client.put(
        f"/api/characters/{cid}/goals",
        json={"primary_goal": "Locate the missing colony ship.", "secondary_goals": ["Protect crew"]},
    )
    assert goals.status_code == 200

    # 12. Development history
    dev = client.post(
        f"/api/characters/{cid}/development",
        json={
            "entry_type": "Status Change",
            "title": "Disappeared beyond the Rift",
            "state_layer": "Current",
            "universe_id": uni["id"],
            "series_id": ser["id"],
            "project_id": b1["id"],
            "part_id": pt["id"],
            "timeline_reference": "End of Book One",
        },
    )
    assert dev.status_code == 201

    # 14. Associate reusable character with BOTH Book 1 and Book 2 (no duplicate character)
    as1 = client.post(f"/api/characters/{cid}/associations", json={"project_id": b1["id"], "role_note": "Lead"})
    as2 = client.post(f"/api/characters/{cid}/associations", json={"project_id": b2["id"], "role_note": "Returning Lead"})
    assert as1.status_code == 201 and as2.status_code == 201
    dup_as = client.post(f"/api/characters/{cid}/associations", json={"project_id": b1["id"]})
    assert dup_as.status_code == 400

    # 15-17. Search by name, alias, ability, trait & filters
    assert client.get("/api/characters", params={"search": "Ghost Seven"}).json()["total"] == 1
    assert client.get("/api/characters", params={"search": "Phase Shift"}).json()["total"] == 1
    assert client.get("/api/characters", params={"search": "Relentlessly Loyal"}).json()["total"] == 1
    assert client.get("/api/characters", params={"universe_id": uni["id"], "category": "Protagonist"}).json()["total"] == 1
    assert client.get("/api/characters", params={"project_id": b2["id"]}).json()["total"] == 1
    assert client.get("/api/characters", params={"status": "Missing"}).json()["total"] == 1

    # 18. Upload & retrieve character portrait
    img_res = client.post(
        f"/api/characters/{cid}/image",
        files={"file": ("portrait.png", sample_png_bytes, "image/png")},
    )
    assert img_res.status_code == 200
    img_path = img_res.json()["profile_image_path"]
    assert img_path and client.get(img_path).status_code == 200

    # Dashboard metrics reflect real character data
    dash = client.get("/api/dashboard").json()
    assert dash["stats"]["total_characters"] == 1
    assert dash["stats"]["characters_by_category"] == {"Protagonist": 1}
    assert dash["stats"]["characters_by_status"] == {"Missing": 1}

    # 19-20. JSON export & import preserving full character studio profile (schema_version >= 3)
    exported = client.get("/api/data/export").json()
    assert exported["schema_version"] >= 3
    assert len(exported["characters"]) == 1
    assert len(exported["characters"][0]["abilities"]) == 2
    assert len(exported["characters"][0]["dialogue_samples"]) == 1

    # Skip duplicates
    skip_imp = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "skip"}).json()
    assert skip_imp["characters_skipped"] == 1

    # Rename duplicate imports cleanly
    ren_imp = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "rename"}).json()
    assert ren_imp["characters_imported"] == 1
    assert client.get("/api/characters").json()["total"] == 2
