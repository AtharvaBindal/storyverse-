"""Comprehensive automated tests for Storyverse V0.4 World Builder."""

from __future__ import annotations


def test_world_builder_full_workflow(client, sample_png_bytes):
    # Setup universe & character from V0.1–V0.3
    uni = client.post("/api/universes", json={"name": "SPACE STORY"}).json()
    ch = client.post("/api/characters", json={"full_name": "Nova Reed", "universe_id": uni["id"], "species": "Terran"}).json()

    # 1. Create dimension
    dim = client.post("/api/locations", json={"name": "Outer Dimension", "location_type": "Dimension", "universe_id": uni["id"]}).json()
    # 2. Create galaxy inside dimension
    gal = client.post("/api/locations", json={"name": "Unknown Galaxy", "location_type": "Galaxy", "universe_id": uni["id"], "parent_location_id": dim["id"]}).json()
    # 3. Create planet inside galaxy + save custom-unit Planet Specs
    planet = client.post("/api/locations", json={"name": "Planet 7", "location_type": "Planet", "universe_id": uni["id"], "parent_location_id": gal["id"]}).json()
    p_specs = client.put(
        f"/api/locations/{planet['id']}/planet-details",
        json={
            "planet_type": "Oceanic",
            "gravity": "0.92 Standard",
            "day_length": "31 cycles",
            "custom_units": [{"label": "Orbital Ring Index", "value": "Tier IV"}],
        },
    )
    assert p_specs.status_code == 200 and p_specs.json()["custom_units"][0]["value"] == "Tier IV"

    # 4. Create two regions inside planet
    r1 = client.post("/api/locations", json={"name": "Northern Region", "location_type": "Region", "universe_id": uni["id"], "parent_location_id": planet["id"]}).json()
    r2 = client.post("/api/locations", json={"name": "Southern Region", "location_type": "Region", "universe_id": uni["id"], "parent_location_id": planet["id"]}).json()

    # 5. Create an independent facility (no parent city required!)
    fac = client.post("/api/locations", json={"name": "Orbital Station Omega", "location_type": "Facility", "universe_id": uni["id"]}).json()
    assert fac["parent_location_id"] is None

    # 6. Create a custom location type
    ct = client.post("/api/location-types", json={"name": "Dyson Ring", "category": "Custom"})
    assert ct.status_code == 201
    dup_ct = client.post("/api/location-types", json={"name": "Dyson Ring"})
    assert dup_ct.status_code == 400

    # 7. Move a location validly (move facility under planet)
    moved = client.patch(f"/api/locations/{fac['id']}", json={"parent_location_id": planet["id"]})
    assert moved.status_code == 200 and moved.json()["parent_location_id"] == planet["id"]

    # 8. Prevent circular hierarchy (dimension cannot be moved under its descendant planet!)
    cyc_self = client.patch(f"/api/locations/{dim['id']}", json={"parent_location_id": dim["id"]})
    assert cyc_self.status_code == 400
    cyc_desc = client.patch(f"/api/locations/{dim['id']}", json={"parent_location_id": planet["id"]})
    assert cyc_desc.status_code == 400

    # Reorder siblings
    reord = client.post("/api/locations/reorder", json={"location_ids": [r2["id"], r1["id"], fac["id"]]})
    assert reord.status_code == 200 and reord.json()["ordered_ids"][0] == r2["id"]

    # 9-10. Create civilization & link to MULTIPLE locations
    civ = client.post("/api/civilizations", json={"name": "Aether League", "universe_id": uni["id"], "primary_location_id": planet["id"], "status": "Active", "technology_level": "Interstellar"}).json()
    assert client.post("/api/world-links/location-civilization", json={"location_id": planet["id"], "civilization_id": civ["id"]}).status_code == 200
    assert client.post("/api/world-links/location-civilization", json={"location_id": fac["id"], "civilization_id": civ["id"]}).status_code == 200
    assert len(client.get(f"/api/civilizations/{civ['id']}").json()["locations"]) == 2

    # 11-12. Create species & link to multiple locations
    sp = client.post("/api/species", json={"name": "Aetherians", "universe_id": uni["id"], "homeworld_id": planet["id"], "classification": "Humanoid", "status": "Existing"}).json()
    assert client.post("/api/world-links/location-species", json={"location_id": planet["id"], "species_id": sp["id"]}).status_code == 200
    assert client.post("/api/world-links/location-species", json={"location_id": r1["id"], "species_id": sp["id"]}).status_code == 200

    # 13. Explicitly link existing V0.3 character to species (does NOT overwrite characters.species text!)
    assert client.post("/api/world-links/character-species", json={"character_id": ch["id"], "species_id": sp["id"]}).status_code == 200
    assert client.get(f"/api/characters/{ch['id']}").json()["species"] == "Terran"

    # 14. Link character to locations & civilization
    assert client.post("/api/world-links/character-location", json={"character_id": ch["id"], "location_id": planet["id"], "relation_type": "Homeworld"}).status_code == 200
    assert client.post("/api/world-links/character-civilization", json={"character_id": ch["id"], "civilization_id": civ["id"], "role_note": "Envoy"}).status_code == 200

    # 15-16. Upload visual map & add clickable marker linked to Northern Region
    map_res = client.post(
        f"/api/locations/{planet['id']}/maps",
        data={"title": "Planet 7 Global Map", "map_type": "Planet Map", "notes": "Draft map"},
        files={"file": ("map.png", sample_png_bytes, "image/png")},
    )
    assert map_res.status_code == 201 and map_res.json()["is_organizational_aid"] is True
    map_id = map_res.json()["id"]
    mk = client.post(
        f"/api/maps/{map_id}/markers",
        json={"label": "Northern Capital", "x_percent": 42.5, "y_percent": 28.0, "linked_location_id": r1["id"]},
    )
    assert mk.status_code == 201 and mk.json()["linked_location_name"] == "Northern Region"

    # Verify breadcrumbs & tree
    planet_detail = client.get(f"/api/locations/{planet['id']}").json()
    assert [b["name"] for b in planet_detail["breadcrumbs"]] == ["Outer Dimension", "Unknown Galaxy", "Planet 7"]
    assert len(planet_detail["maps"]) == 1 and len(planet_detail["maps"][0]["markers"]) == 1
    assert len(client.get("/api/locations/tree", params={"universe_id": uni["id"]}).json()) == 1

    # 17-19. Global world search
    assert any(i["name"] == "Planet 7" for i in client.get("/api/world-search", params={"q": "Planet 7"}).json()["items"])
    assert any(i["name"] == "Aether League" for i in client.get("/api/world-search", params={"q": "Aether", "entity_type": "civilization"}).json()["items"])
    assert any(i["name"] == "Aetherians" for i in client.get("/api/world-search", params={"q": "Aether", "entity_type": "species"}).json()["items"])

    # Verify Dashboard live World Builder counts
    dash = client.get("/api/dashboard").json()["stats"]
    assert dash["total_locations"] == 6
    assert dash["total_planets"] == 1
    assert dash["total_dimensions"] == 1
    assert dash["total_civilizations"] == 1
    assert dash["total_species"] == 1

    # 20-21. Export JSON (schema_version >= 4; 5 in V0.5) & import cleanly with rename
    exported = client.get("/api/data/export").json()
    assert exported["schema_version"] >= 4
    assert len(exported["locations"]) == 6
    assert len(exported["civilizations"]) == 1
    assert len(exported["species"]) == 1
    assert len(exported["location_types"]) == 1

    reimp = client.post("/api/data/import", json={"payload": exported, "duplicate_strategy": "rename"}).json()
    assert reimp["locations_imported"] == 6
    assert reimp["civilizations_imported"] == 1
    assert reimp["species_imported"] == 1

    # Safe location delete promotes children up instead of silently destroying them
    del_gal = client.request("DELETE", f"/api/locations/{gal['id']}", json={"mode": "promote", "confirm": True})
    assert del_gal.status_code == 200
    assert client.get(f"/api/locations/{planet['id']}").json()["parent_location_id"] == dim["id"]
