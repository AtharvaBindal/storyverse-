"""Automated tests for Universe CRUD, cover images, and safe deletion."""

from __future__ import annotations


def test_universe_crud_and_search_sort(client):
    # Initially empty
    res = client.get("/api/universes")
    assert res.status_code == 200
    assert res.json() == []

    # Create two universes
    u1 = client.post(
        "/api/universes",
        json={"name": "Aetherium", "description": "Floating archipelagos of stormglass."},
    )
    assert u1.status_code == 201
    u1_data = u1.json()
    assert u1_data["name"] == "Aetherium"
    assert u1_data["project_count"] == 0

    u2 = client.post(
        "/api/universes",
        json={"name": "Cinderfall", "description": "Volcanic empires below twin moons."},
    )
    assert u2.status_code == 201

    # Reject empty/whitespace name
    bad = client.post("/api/universes", json={"name": "   ", "description": "bad"})
    assert bad.status_code == 422

    # Search
    search_res = client.get("/api/universes", params={"search": "stormglass"})
    assert search_res.status_code == 200
    assert [u["name"] for u in search_res.json()] == ["Aetherium"]

    # Sort A-Z
    sort_res = client.get("/api/universes", params={"sort": "name_asc"})
    assert [u["name"] for u in sort_res.json()] == ["Aetherium", "Cinderfall"]

    # Update
    upd = client.patch(
        f"/api/universes/{u1_data['id']}",
        json={"name": "Aetherium Prime", "description": "Expanded stormglass realm."},
    )
    assert upd.status_code == 200
    assert upd.json()["name"] == "Aetherium Prime"
    assert upd.json()["description"] == "Expanded stormglass realm."


def test_universe_cover_upload_and_removal(client, sample_png_bytes):
    u = client.post("/api/universes", json={"name": "Nebula Gate"}).json()

    # Reject non-image spoofed bytes
    bad = client.post(
        f"/api/universes/{u['id']}/cover",
        files={"file": ("fake.png", b"not actually a png", "image/png")},
    )
    assert bad.status_code == 400

    # Accept valid PNG
    ok = client.post(
        f"/api/universes/{u['id']}/cover",
        files={"file": ("cover.png", sample_png_bytes, "image/png")},
    )
    assert ok.status_code == 200
    cover_url = ok.json()["cover_image_path"]
    assert cover_url and cover_url.startswith("/uploads/")

    # Cover is served properly
    img_res = client.get(cover_url)
    assert img_res.status_code == 200
    assert img_res.content == sample_png_bytes

    # Remove cover
    rem = client.delete(f"/api/universes/{u['id']}/cover")
    assert rem.status_code == 200
    assert rem.json()["cover_image_path"] is None


def test_universe_safe_deletion_modes(client):
    u1 = client.post("/api/universes", json={"name": "Source Realm"}).json()
    u2 = client.post("/api/universes", json={"name": "Destination Realm"}).json()
    p1 = client.post(
        "/api/projects",
        json={"title": "Book One", "universe_id": u1["id"], "project_type": "Novel"},
    ).json()

    # Must confirm explicitly
    unconfirmed = client.request(
        "DELETE",
        f"/api/universes/{u1['id']}",
        json={"mode": "unassign", "confirm": False},
    )
    assert unconfirmed.status_code == 400

    # Mode 1: unassign keeps project safe
    del1 = client.request(
        "DELETE",
        f"/api/universes/{u1['id']}",
        json={"mode": "unassign", "confirm": True},
    )
    assert del1.status_code == 200
    assert del1.json()["affected_projects"] == 1
    p1_after = client.get(f"/api/projects/{p1['id']}").json()
    assert p1_after["universe_id"] is None

    # Reattach project to u2, then reassign to u3 on delete
    u3 = client.post("/api/universes", json={"name": "Final Home"}).json()
    client.patch(f"/api/projects/{p1['id']}", json={"universe_id": u2["id"]})

    del2 = client.request(
        "DELETE",
        f"/api/universes/{u2['id']}",
        json={"mode": "reassign", "target_universe_id": u3["id"], "confirm": True},
    )
    assert del2.status_code == 200
    assert client.get(f"/api/projects/{p1['id']}").json()["universe_id"] == u3["id"]

    # Mode 3: explicit delete_projects removes both
    del3 = client.request(
        "DELETE",
        f"/api/universes/{u3['id']}",
        json={"mode": "delete_projects", "confirm": True},
    )
    assert del3.status_code == 200
    assert client.get(f"/api/projects/{p1['id']}").status_code == 404
