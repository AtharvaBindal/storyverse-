"""Comprehensive automated tests for Storyverse V0.7: Timeline & Temporal Canon.

Covers multiple calendars & custom units, bidirectional conversions (constant,
variable, stasis, reversed), multiple clocks preserving disputed dates side by
side, relative ordering & circular chronology warning detection, parallel &
branched timelines with comparison, character experienced vs chronological age,
explicit character knowledge boundaries, dashboard stats, and schema_version 7
JSON export/import round-trip.
"""

from __future__ import annotations


def test_v07_timeline_temporal_canon_full_workflow(client):
    uni = client.post("/api/universes", json={"name": "Chrono Universe"}).json()
    ch = client.post("/api/characters", json={"full_name": "Kael Observer", "universe_id": uni["id"]}).json()
    ch2 = client.post("/api/characters", json={"full_name": "Sera Archivist", "universe_id": uni["id"]}).json()
    loc = client.post("/api/locations", json={"name": "Outer Rift", "location_type": "Dimension", "universe_id": uni["id"]}).json()

    # 1. Multiple custom time systems & incomplete calendar support
    ts_a = client.post("/api/time-systems", json={
        "name": "Dimension A Clock", "universe_id": uni["id"], "calendar_type": "Dimensional",
        "is_complete": False,
        "months": [{"name": "First Pulse", "days": 40}, {"name": "Amber Tide", "days": 38}],
    }).json()
    ts_b = client.post("/api/time-systems", json={
        "name": "Dimension B Clock", "universe_id": uni["id"], "calendar_type": "Dimensional",
        "is_complete": False,
    }).json()
    u = client.post(f"/api/time-systems/{ts_a['id']}/units", json={
        "name": "Shard", "units_per_parent": 10, "parent_unit_name": "Cycle",
    })
    assert u.status_code == 201

    # 2. Bidirectional conversion (1 hour A = 12 hours B)
    conv = client.post("/api/time-conversions", json={
        "source_time_system_id": ts_a["id"], "target_time_system_id": ts_b["id"],
        "source_quantity": 1, "source_unit": "hour",
        "target_quantity": 12, "target_unit": "hour",
        "temporal_condition": "Time Dilation", "conversion_type": "constant",
    }).json()
    fwd = client.post("/api/time-conversions/calculate", json={"conversion_id": conv["id"], "input_value": 2, "direction": "forward"}).json()
    rev = client.post("/api/time-conversions/calculate", json={"conversion_id": conv["id"], "input_value": 24, "direction": "reverse"}).json()
    assert fwd["output_value"] == 24.0
    assert fwd["input_clock_name"] == "Dimension A Clock"
    assert fwd["output_clock_name"] == "Dimension B Clock"
    assert rev["output_value"] == 2.0

    # Stasis returns None with warning instead of fabricating a number
    conv_stasis = client.post("/api/time-conversions", json={
        "source_time_system_id": ts_a["id"], "target_time_system_id": ts_b["id"],
        "temporal_condition": "Temporal Stasis", "conversion_type": "variable", "is_ambiguous": True,
    }).json()
    st = client.post("/api/time-conversions/calculate", json={"conversion_id": conv_stasis["id"], "input_value": 5}).json()
    assert st["output_value"] is None
    assert len(st["warnings"]) >= 1

    # Reversed time flow flips output sign with warning
    conv_rev = client.post("/api/time-conversions", json={
        "source_time_system_id": ts_a["id"], "target_time_system_id": ts_b["id"],
        "source_quantity": 1, "source_unit": "day", "target_quantity": 3, "target_unit": "year",
        "temporal_condition": "Reversed Time Flow", "direction_mode": "reversed",
    }).json()
    rv = client.post("/api/time-conversions/calculate", json={"conversion_id": conv_rev["id"], "input_value": 1}).json()
    assert rv["output_value"] == -3.0

    # 3. Parallel timelines, branching, and comparison
    tl_main = client.post("/api/timelines", json={"name": "Prime Timeline", "universe_id": uni["id"], "primary_time_system_id": ts_a["id"]}).json()
    ev1 = client.post("/api/events", json={
        "name": "Breach of the Gate", "universe_id": uni["id"], "primary_time_system_id": ts_a["id"],
        "timeline_ids": [tl_main["id"]], "primary_date_label": "Cycle 10", "date_precision": "Disputed", "sort_order_num": 10,
    }).json()
    ev2 = client.post("/api/events", json={
        "name": "Siege of Glass", "universe_id": uni["id"], "timeline_ids": [tl_main["id"]],
        "date_precision": "Approximate Date", "sort_order_num": 20,
    }).json()
    tl_alt = client.post(f"/api/timelines/{tl_main['id']}/branch", json={
        "name": "Alternate Branch Alpha", "origin_event_id": ev1["id"], "origin_note": "Gate held closed",
    }).json()
    cmp_res = client.get(f"/api/timelines/compare?a={tl_main['id']}&b={tl_alt['id']}").json()
    assert len(cmp_res["shared_events"]) == 1
    assert cmp_res["only_in_a"][0]["id"] == ev2["id"]

    # 4. Multiple clocks preserving disputed timestamps side by side + conflicting sources
    assert client.post(f"/api/events/{ev1['id']}/timestamps", json={
        "time_system_id": ts_a["id"], "clock_role": "Participant Experienced", "character_id": ch["id"],
        "date_label": "1 hour local", "elapsed_label": "1h", "is_disputed": False,
    }).status_code == 201
    assert client.post(f"/api/events/{ev1['id']}/timestamps", json={
        "time_system_id": ts_b["id"], "clock_role": "Observer External", "location_id": loc["id"],
        "date_label": "12 hours external", "elapsed_label": "12h", "is_disputed": True,
    }).status_code == 201
    client.post(f"/api/events/{ev1['id']}/sources", json={"source_label": "Codex I", "proposed_date_label": "Year 100"})
    client.post(f"/api/events/{ev1['id']}/sources", json={"source_label": "Codex II", "proposed_date_label": "Year 104"})

    # 5. Relative ordering & circular chronology detection (NEVER auto-rearranged)
    assert client.post("/api/event-relationships", json={"source_event_id": ev1["id"], "target_event_id": ev2["id"], "relation_type": "Before"}).status_code == 201
    assert client.post("/api/event-relationships", json={"source_event_id": ev2["id"], "target_event_id": ev1["id"], "relation_type": "Before"}).status_code == 201

    # 6. Character experienced time & explicit knowledge boundary
    client.post(f"/api/events/{ev1['id']}/participants", json={"entity_type": "character", "entity_id": ch["id"], "role": "Witness"})
    # Ensure NO auto-created knowledge record exists for either character
    assert len(client.get(f"/api/knowledge-records?event_id={ev1['id']}").json()) == 0

    exp = client.put(f"/api/characters/{ch['id']}/experienced-time", json={
        "chronological_age_label": "140 years", "subjective_age_label": "28 years",
        "time_in_stasis": "112 years", "is_estimated": True,
    })
    assert exp.status_code == 200
    assert exp.json()["subjective_age_label"] == "28 years"

    kn = client.post("/api/knowledge-records", json={
        "character_id": ch2["id"], "event_id": ev1["id"],
        "information_title": "Who opened the Gate",
        "how_learned": "Rumour", "is_accurate": "Inaccurate", "completeness": "Partial",
        "character_belief": "Believes Kael opened it.", "was_later_corrected": False,
    })
    assert kn.status_code == 201

    # 7. Continuity warnings engine catches cycle, disputed dates, conflicting sources, ambiguity, false belief
    warnings = client.get("/api/temporal-warnings").json()
    codes = {w["code"] for w in warnings}
    assert "CIRCULAR_CHRONOLOGY" in codes
    assert "DISPUTED_TIMESTAMP" in codes
    assert "CONFLICTING_SOURCE_DATES" in codes
    assert "AMBIGUOUS_CONVERSION" in codes
    assert "UNCORRECTED_FALSE_BELIEF" in codes

    # 8. Dashboard & schema_version 7 export/import
    dash = client.get("/api/dashboard").json()["stats"]
    assert dash["total_time_systems"] == 2
    assert dash["total_timelines"] == 2
    assert dash["total_events"] == 2
    assert dash["disputed_events"] == 1
    assert dash["total_knowledge_records"] == 1
    assert dash["temporal_warnings_count"] >= 5

    exported = client.get("/api/data/export").json()
    assert exported["schema_version"] == 7
    assert len(exported["time_systems"]) == 2
    assert len(exported["events"]) == 2
    assert len(exported["character_knowledge_records"]) == 1
    imp = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "skip"})
    assert imp.status_code == 200
    assert client.get("/api/dashboard").json()["stats"]["total_events"] == 2
