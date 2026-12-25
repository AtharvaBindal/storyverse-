"""Service layer for Storyverse V0.4 World Builder."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

import app.config as config
from app.models.character import Character
from app.models.universe import Universe
from app.models.world import (
    CharacterCivilization,
    CharacterLocation,
    CharacterSpecies,
    Civilization,
    Location,
    LocationCivilization,
    LocationSpecies,
    LocationType,
    MapAsset,
    MapMarker,
    PlanetDetails,
    Species,
)
from app.schemas.world import (
    BreadcrumbItem,
    CivilizationCreate,
    CivilizationRead,
    CivilizationUpdate,
    CustomUnitItem,
    LinkCharacterCivRequest,
    LinkCharacterLocationRequest,
    LinkCharacterSpeciesRequest,
    LinkLocationCivRequest,
    LinkLocationSpeciesRequest,
    LinkedCharacterItem,
    LinkedCivItem,
    LinkedSpeciesItem,
    LocationCreate,
    LocationDeleteRequest,
    LocationDetailRead,
    LocationSummaryRead,
    LocationTreeNode,
    LocationTypeCreate,
    LocationTypeRead,
    LocationUpdate,
    MapAssetRead,
    MapMarkerCreate,
    MapMarkerRead,
    PlanetDetailsSchema,
    SpeciesCreate,
    SpeciesRead,
    SpeciesUpdate,
)
from app.utils.file_utils import delete_cover_image_file, validate_and_save_cover_image
from app.utils.time_utils import utc_now


# ---------- Location Types ----------

def ensure_preset_location_types(db: Session) -> None:
    existing = {n.lower() for n in db.scalars(select(LocationType.name)).all()}
    added = False
    now = utc_now()
    for name, category in config.PRESET_LOCATION_TYPES:
        if name.lower() not in existing:
            db.add(LocationType(name=name, category=category, is_custom=False, created_at=now))
            added = True
    if added:
        db.commit()


def list_location_types(db: Session) -> list[LocationTypeRead]:
    ensure_preset_location_types(db)
    rows = list(db.scalars(select(LocationType).order_by(LocationType.is_custom.asc(), LocationType.category.asc(), LocationType.name.asc())).all())
    return [LocationTypeRead.model_validate(r) for r in rows]


def create_location_type(db: Session, data: LocationTypeCreate) -> LocationTypeRead:
    existing = db.scalar(select(LocationType).where(func.lower(LocationType.name) == data.name.lower()))
    if existing is not None:
        raise ValueError(f"Location type '{data.name}' already exists.")
    row = LocationType(name=data.name, category=data.category.strip() or "Custom", is_custom=True, created_at=utc_now())
    db.add(row)
    db.commit()
    db.refresh(row)
    return LocationTypeRead.model_validate(row)


# ---------- Hierarchy helpers & cycle prevention ----------

def _assert_no_cycle(db: Session, location_id: int, new_parent_id: int | None) -> None:
    if new_parent_id is None:
        return
    if new_parent_id == location_id:
        raise ValueError("A location cannot be its own parent.")
    visited: set[int] = {location_id}
    cur_id: int | None = new_parent_id
    while cur_id is not None:
        if cur_id in visited:
            raise ValueError("Circular hierarchy detected: a location cannot be moved inside its own descendant.")
        visited.add(cur_id)
        parent_row = db.scalar(select(Location.parent_location_id).where(Location.id == cur_id))
        cur_id = int(parent_row) if parent_row is not None else None


def _build_breadcrumbs(loc: Location, all_locs_map: dict[int, Location]) -> list[BreadcrumbItem]:
    chain: list[BreadcrumbItem] = []
    seen: set[int] = set()
    cur: Location | None = loc
    while cur is not None and cur.id not in seen:
        seen.add(cur.id)
        chain.append(BreadcrumbItem(id=cur.id, name=cur.name, location_type=cur.location_type))
        cur = all_locs_map.get(cur.parent_location_id) if cur.parent_location_id else None
    chain.reverse()
    return chain


def _to_planet_details(row: PlanetDetails | None) -> PlanetDetailsSchema | None:
    if row is None:
        return None
    units: list[CustomUnitItem] = []
    try:
        parsed = json.loads(row.custom_units_json or "[]")
        if isinstance(parsed, list):
            for u in parsed:
                if isinstance(u, dict) and str(u.get("label", "")).strip():
                    units.append(CustomUnitItem(label=str(u["label"]), value=str(u.get("value", ""))))
    except (ValueError, TypeError):
        pass
    return PlanetDetailsSchema(
        planet_type=row.planet_type, diameter=row.diameter, gravity=row.gravity,
        atmosphere=row.atmosphere, temperature_range=row.temperature_range,
        day_length=row.day_length, year_length=row.year_length, moon_count=row.moon_count,
        surface_composition=row.surface_composition, water_coverage=row.water_coverage,
        land_coverage=row.land_coverage, climate=row.climate, ecosystem=row.ecosystem,
        population=row.population, native_species=row.native_species,
        civilizations_note=row.civilizations_note, political_structure=row.political_structure,
        technology_level=row.technology_level, environmental_dangers=row.environmental_dangers,
        landmarks=row.landmarks, historical_events=row.historical_events,
        additional_notes=row.additional_notes, custom_units=units,
    )


def _location_counts(db: Session, loc_ids: list[int]) -> dict[int, dict[str, int]]:
    out = {lid: {"children": 0, "civs": 0, "species": 0, "chars": 0} for lid in loc_ids}
    if not loc_ids:
        return out
    for pid, cnt in db.execute(select(Location.parent_location_id, func.count(Location.id)).where(Location.parent_location_id.in_(loc_ids)).group_by(Location.parent_location_id)).all():
        out[int(pid)]["children"] = int(cnt)
    for lid, cnt in db.execute(select(LocationCivilization.location_id, func.count(LocationCivilization.id)).where(LocationCivilization.location_id.in_(loc_ids)).group_by(LocationCivilization.location_id)).all():
        out[int(lid)]["civs"] = int(cnt)
    for lid, cnt in db.execute(select(LocationSpecies.location_id, func.count(LocationSpecies.id)).where(LocationSpecies.location_id.in_(loc_ids)).group_by(LocationSpecies.location_id)).all():
        out[int(lid)]["species"] = int(cnt)
    for lid, cnt in db.execute(select(CharacterLocation.location_id, func.count(CharacterLocation.id)).where(CharacterLocation.location_id.in_(loc_ids)).group_by(CharacterLocation.location_id)).all():
        out[int(lid)]["chars"] = int(cnt)
    return out


def _build_summary(loc: Location, counts: dict[str, int], loc_map: dict[int, Location]) -> LocationSummaryRead:
    crumbs = _build_breadcrumbs(loc, loc_map)
    path_parts = [loc.universe.name] if loc.universe else []
    path_parts.extend(b.name for b in crumbs[:-1])
    parent_loc = loc_map.get(loc.parent_location_id) if loc.parent_location_id else None
    return LocationSummaryRead(
        id=loc.id, universe_id=loc.universe_id,
        universe_name=loc.universe.name if loc.universe else None,
        parent_location_id=loc.parent_location_id,
        parent_location_name=parent_loc.name if parent_loc else None,
        name=loc.name, location_type=loc.location_type, sort_order=loc.sort_order,
        short_summary=loc.short_summary, description=loc.description,
        cover_image_path=loc.cover_image_path, tags=loc.tags, canon_status=loc.canon_status,
        child_count=counts["children"], civilization_count=counts["civs"],
        species_count=counts["species"], character_count=counts["chars"],
        hierarchy_path=" › ".join(path_parts), updated_at=loc.updated_at,
    )


def list_locations(
    db: Session,
    universe_id: int | None = None,
    parent_location_id: int | None = None,
    location_type: str | None = None,
    search: str | None = None,
    sort: str = "updated_desc",
    limit: int = 200,
    offset: int = 0,
) -> list[LocationSummaryRead]:
    stmt = select(Location).options(joinedload(Location.universe))
    if universe_id is not None:
        stmt = stmt.where(Location.universe_id == universe_id)
    if parent_location_id is not None:
        stmt = stmt.where(Location.parent_location_id == parent_location_id)
    if location_type and location_type.strip():
        stmt = stmt.where(func.lower(Location.location_type) == location_type.strip().lower())
    if search and search.strip():
        p = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(Location.name.ilike(p), Location.description.ilike(p), Location.short_summary.ilike(p), Location.tags.ilike(p), Location.location_type.ilike(p))
        )
    sort_map = {
        "order_asc": Location.sort_order.asc(),
        "updated_desc": Location.updated_at.desc(),
        "name_asc": func.lower(Location.name).asc(),
        "name_desc": func.lower(Location.name).desc(),
    }
    stmt = stmt.order_by(sort_map.get(sort, Location.updated_at.desc()), Location.id.asc())
    rows = list(db.scalars(stmt.offset(offset).limit(limit)).all())

    all_locs = {l.id: l for l in db.scalars(select(Location)).all()}
    counts_map = _location_counts(db, [r.id for r in rows])
    return [_build_summary(r, counts_map[r.id], all_locs) for r in rows]


def get_location_tree(db: Session, universe_id: int | None = None) -> list[LocationTreeNode]:
    stmt = select(Location).order_by(Location.sort_order.asc(), func.lower(Location.name).asc(), Location.id.asc())
    if universe_id is not None:
        stmt = stmt.where(Location.universe_id == universe_id)
    all_rows = list(db.scalars(stmt).all())
    nodes: dict[int, LocationTreeNode] = {
        r.id: LocationTreeNode(
            id=r.id, name=r.name, location_type=r.location_type,
            universe_id=r.universe_id, parent_location_id=r.parent_location_id,
            sort_order=r.sort_order, children=[],
        )
        for r in all_rows
    }
    roots: list[LocationTreeNode] = []
    for r in all_rows:
        node = nodes[r.id]
        if r.parent_location_id is not None and r.parent_location_id in nodes:
            nodes[r.parent_location_id].children.append(node)
        else:
            roots.append(node)
    return roots


def get_location_detail(db: Session, location_id: int, touch_accessed: bool = False) -> LocationDetailRead | None:
    loc = db.scalar(
        select(Location)
        .options(
            joinedload(Location.universe),
            joinedload(Location.planet_details),
            joinedload(Location.maps).joinedload(MapAsset.markers).joinedload(MapMarker.linked_location),
        )
        .where(Location.id == location_id)
    )
    if loc is None:
        return None
    if touch_accessed:
        loc.last_accessed_at = utc_now()
        db.commit()

    all_locs = {l.id: l for l in db.scalars(select(Location).options(joinedload(Location.universe))).all()}
    child_rows = sorted(
        [l for l in all_locs.values() if l.parent_location_id == location_id],
        key=lambda x: (x.sort_order, x.name.lower(), x.id),
    )
    child_counts = _location_counts(db, [c.id for c in child_rows])
    children = [_build_summary(c, child_counts[c.id], all_locs) for c in child_rows]

    civ_links = list(db.scalars(select(LocationCivilization).options(joinedload(LocationCivilization.civilization)).where(LocationCivilization.location_id == location_id)).all())
    sp_links = list(db.scalars(select(LocationSpecies).options(joinedload(LocationSpecies.species)).where(LocationSpecies.location_id == location_id)).all())
    ch_links = list(db.scalars(select(CharacterLocation).options(joinedload(CharacterLocation.character)).where(CharacterLocation.location_id == location_id)).all())

    maps_read = [
        MapAssetRead(
            id=m.id, location_id=m.location_id, title=m.title, map_type=m.map_type,
            image_path=m.image_path, notes=m.notes, is_organizational_aid=m.is_organizational_aid,
            created_at=m.created_at,
            markers=[
                MapMarkerRead(
                    id=mk.id, map_id=mk.map_id, linked_location_id=mk.linked_location_id,
                    linked_location_name=mk.linked_location.name if mk.linked_location else None,
                    label=mk.label, x_percent=mk.x_percent, y_percent=mk.y_percent, notes=mk.notes,
                )
                for mk in sorted(m.markers, key=lambda x: x.id)
            ],
        )
        for m in sorted(loc.maps, key=lambda x: x.id)
    ]

    parent_loc = all_locs.get(loc.parent_location_id) if loc.parent_location_id else None
    return LocationDetailRead(
        id=loc.id, universe_id=loc.universe_id,
        universe_name=loc.universe.name if loc.universe else None,
        parent_location_id=loc.parent_location_id,
        parent_location_name=parent_loc.name if parent_loc else None,
        name=loc.name, location_type=loc.location_type, sort_order=loc.sort_order,
        short_summary=loc.short_summary, description=loc.description,
        cover_image_path=loc.cover_image_path,
        physical_characteristics=loc.physical_characteristics,
        environmental_conditions=loc.environmental_conditions,
        climate=loc.climate, geography=loc.geography, size_dimensions=loc.size_dimensions,
        population=loc.population, known_inhabitants=loc.known_inhabitants,
        political_status=loc.political_status, current_condition=loc.current_condition,
        historical_notes=loc.historical_notes, notes_references=loc.notes_references,
        tags=loc.tags, canon_status=loc.canon_status,
        breadcrumbs=_build_breadcrumbs(loc, all_locs),
        planet_details=_to_planet_details(loc.planet_details),
        children=children,
        civilizations=[
            LinkedCivItem(
                link_id=lk.id, civilization_id=lk.civilization.id,
                name=lk.civilization.name, status=lk.civilization.status,
                technology_level=lk.civilization.technology_level, notes=lk.notes,
            )
            for lk in civ_links if lk.civilization
        ],
        species=[
            LinkedSpeciesItem(
                link_id=lk.id, species_id=lk.species.id,
                name=lk.species.name, classification=lk.species.classification,
                status=lk.species.status, notes=lk.notes,
            )
            for lk in sp_links if lk.species
        ],
        characters=[
            LinkedCharacterItem(
                link_id=lk.id, character_id=lk.character.id,
                full_name=lk.character.full_name, category=lk.character.category,
                status=lk.character.status, relation_type=lk.relation_type, notes=lk.notes,
            )
            for lk in ch_links if lk.character
        ],
        maps=maps_read,
        created_at=loc.created_at, updated_at=loc.updated_at,
    )


def create_location(db: Session, data: LocationCreate) -> LocationDetailRead:
    if data.universe_id is not None and db.get(Universe, data.universe_id) is None:
        raise LookupError("Selected universe does not exist.")
    if data.parent_location_id is not None and db.get(Location, data.parent_location_id) is None:
        raise LookupError("Parent location does not exist.")

    next_order = data.sort_order
    if next_order is None:
        q = select(func.max(Location.sort_order)).where(
            Location.parent_location_id == data.parent_location_id
            if data.parent_location_id is not None
            else Location.parent_location_id.is_(None)
        )
        next_order = int(db.scalar(q) or 0) + 1

    now = utc_now()
    loc = Location(
        name=data.name, location_type=data.location_type.strip() or "Region",
        universe_id=data.universe_id, parent_location_id=data.parent_location_id,
        sort_order=next_order, short_summary=data.short_summary, description=data.description,
        physical_characteristics=data.physical_characteristics,
        environmental_conditions=data.environmental_conditions, climate=data.climate,
        geography=data.geography, size_dimensions=data.size_dimensions, population=data.population,
        known_inhabitants=data.known_inhabitants, political_status=data.political_status,
        current_condition=data.current_condition, historical_notes=data.historical_notes,
        notes_references=data.notes_references, tags=data.tags, canon_status=data.canon_status,
        created_at=now, updated_at=now,
    )
    db.add(loc)
    db.commit()
    return get_location_detail(db, loc.id)  # type: ignore[return-value]


def update_location(db: Session, location_id: int, data: LocationUpdate) -> LocationDetailRead | None:
    loc = db.get(Location, location_id)
    if loc is None:
        return None

    if data.make_root:
        loc.parent_location_id = None
    elif data.parent_location_id is not None:
        if db.get(Location, data.parent_location_id) is None:
            raise LookupError("Target parent location does not exist.")
        _assert_no_cycle(db, location_id, data.parent_location_id)
        loc.parent_location_id = data.parent_location_id

    if data.unassign_universe:
        loc.universe_id = None
    elif data.universe_id is not None:
        if db.get(Universe, data.universe_id) is None:
            raise LookupError("Target universe does not exist.")
        loc.universe_id = data.universe_id

    for field in (
        "name", "location_type", "sort_order", "short_summary", "description",
        "physical_characteristics", "environmental_conditions", "climate", "geography",
        "size_dimensions", "population", "known_inhabitants", "political_status",
        "current_condition", "historical_notes", "notes_references", "tags", "canon_status",
    ):
        val = getattr(data, field)
        if val is not None:
            setattr(loc, field, val)

    loc.updated_at = utc_now()
    db.commit()
    return get_location_detail(db, location_id)


def reorder_locations(db: Session, location_ids: list[int]) -> list[int]:
    rows = list(db.scalars(select(Location).where(Location.id.in_(location_ids))).all())
    by_id = {r.id: r for r in rows}
    now = utc_now()
    ordered: list[int] = []
    seen: set[int] = set()
    for lid in location_ids:
        if lid in by_id and lid not in seen:
            ordered.append(lid)
            seen.add(lid)
    for idx, lid in enumerate(ordered, start=1):
        by_id[lid].sort_order = idx
        by_id[lid].updated_at = now
    db.commit()
    return ordered


def delete_location_safely(db: Session, location_id: int, req: LocationDeleteRequest) -> dict:
    if not req.confirm:
        raise ValueError("Deletion requires explicit confirmation.")
    loc = db.get(Location, location_id)
    if loc is None:
        raise LookupError("Location not found.")

    children = list(db.scalars(select(Location).where(Location.parent_location_id == location_id)).all())
    covers: list[str | None] = [loc.cover_image_path]
    for m in db.scalars(select(MapAsset).where(MapAsset.location_id == location_id)).all():
        covers.append(m.image_path)

    if req.mode == "delete_children":
        # Collect entire subtree iteratively
        to_delete = [loc]
        queue = list(children)
        while queue:
            cur = queue.pop()
            to_delete.append(cur)
            covers.append(cur.cover_image_path)
            for m in db.scalars(select(MapAsset).where(MapAsset.location_id == cur.id)).all():
                covers.append(m.image_path)
            queue.extend(db.scalars(select(Location).where(Location.parent_location_id == cur.id)).all())
        count = len(to_delete)
        for item in reversed(to_delete):
            db.delete(item)
        msg = f"Deleted '{loc.name}' and {count - 1} child location(s)."
    else:  # promote children safely to parent
        for ch in children:
            ch.parent_location_id = loc.parent_location_id
        db.flush()
        db.delete(loc)
        msg = (
            f"Deleted '{loc.name}' and promoted {len(children)} child location(s) up one level."
            if children
            else f"Deleted '{loc.name}'."
        )

    db.commit()
    for p in covers:
        delete_cover_image_file(p)
    return {"deleted_location_id": location_id, "message": msg}


def set_location_cover(db: Session, location_id: int, filename: str | None, content: bytes) -> LocationDetailRead | None:
    loc = db.get(Location, location_id)
    if loc is None:
        return None
    old = loc.cover_image_path
    loc.cover_image_path = validate_and_save_cover_image(filename, content)
    loc.updated_at = utc_now()
    db.commit()
    if old and old != loc.cover_image_path:
        delete_cover_image_file(old)
    return get_location_detail(db, location_id)


def remove_location_cover(db: Session, location_id: int) -> LocationDetailRead | None:
    loc = db.get(Location, location_id)
    if loc is None:
        return None
    old = loc.cover_image_path
    loc.cover_image_path = None
    loc.updated_at = utc_now()
    db.commit()
    delete_cover_image_file(old)
    return get_location_detail(db, location_id)


def save_planet_details(db: Session, location_id: int, data: PlanetDetailsSchema) -> PlanetDetailsSchema:
    loc = db.get(Location, location_id)
    if loc is None:
        raise LookupError("Location not found.")
    row = db.scalar(select(PlanetDetails).where(PlanetDetails.location_id == location_id))
    if row is None:
        row = PlanetDetails(location_id=location_id)
        db.add(row)
    for field in (
        "planet_type", "diameter", "gravity", "atmosphere", "temperature_range",
        "day_length", "year_length", "moon_count", "surface_composition",
        "water_coverage", "land_coverage", "climate", "ecosystem", "population",
        "native_species", "civilizations_note", "political_structure",
        "technology_level", "environmental_dangers", "landmarks",
        "historical_events", "additional_notes",
    ):
        setattr(row, field, getattr(data, field))
    row.custom_units_json = json.dumps([u.model_dump() for u in data.custom_units], ensure_ascii=False)
    row.updated_at = utc_now()
    loc.updated_at = utc_now()
    db.commit()
    return _to_planet_details(row)  # type: ignore[return-value]


# ---------- Visual Maps & Markers ----------

def upload_map_asset(db: Session, location_id: int, title: str, map_type: str, notes: str, filename: str | None, content: bytes) -> MapAssetRead:
    loc = db.get(Location, location_id)
    if loc is None:
        raise LookupError("Location not found.")
    img_path = validate_and_save_cover_image(filename, content)
    row = MapAsset(
        location_id=location_id, title=title.strip() or "Map",
        map_type=map_type.strip() or "Custom Map", image_path=img_path,
        notes=notes.strip(), is_organizational_aid=True, created_at=utc_now(),
    )
    db.add(row)
    loc.updated_at = utc_now()
    db.commit()
    db.refresh(row)
    return MapAssetRead(
        id=row.id, location_id=row.location_id, title=row.title, map_type=row.map_type,
        image_path=row.image_path, notes=row.notes, is_organizational_aid=row.is_organizational_aid,
        markers=[], created_at=row.created_at,
    )


def delete_map_asset(db: Session, map_id: int) -> bool:
    row = db.get(MapAsset, map_id)
    if row is None:
        return False
    img = row.image_path
    db.delete(row)
    db.commit()
    delete_cover_image_file(img)
    return True


def add_map_marker(db: Session, map_id: int, data: MapMarkerCreate) -> MapMarkerRead:
    if db.get(MapAsset, map_id) is None:
        raise LookupError("Map not found.")
    if data.linked_location_id is not None and db.get(Location, data.linked_location_id) is None:
        raise LookupError("Linked location does not exist.")
    row = MapMarker(
        map_id=map_id, linked_location_id=data.linked_location_id,
        label=data.label.strip(), x_percent=data.x_percent, y_percent=data.y_percent,
        notes=data.notes.strip(), created_at=utc_now(),
    )
    db.add(row)
    db.commit()
    linked_name = db.scalar(select(Location.name).where(Location.id == row.linked_location_id)) if row.linked_location_id else None
    return MapMarkerRead(
        id=row.id, map_id=row.map_id, linked_location_id=row.linked_location_id,
        linked_location_name=linked_name, label=row.label,
        x_percent=row.x_percent, y_percent=row.y_percent, notes=row.notes,
    )


def delete_map_marker(db: Session, marker_id: int) -> bool:
    row = db.get(MapMarker, marker_id)
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


# ---------- Civilizations ----------

def _to_civ_read(db: Session, c: Civilization) -> CivilizationRead:
    loc_links = list(db.scalars(select(LocationCivilization).options(joinedload(LocationCivilization.location)).where(LocationCivilization.civilization_id == c.id)).all())
    ch_links = list(db.scalars(select(CharacterCivilization).options(joinedload(CharacterCivilization.character)).where(CharacterCivilization.civilization_id == c.id)).all())
    return CivilizationRead(
        id=c.id, universe_id=c.universe_id,
        universe_name=c.universe.name if c.universe else None,
        primary_location_id=c.primary_location_id,
        primary_location_name=c.primary_location.name if c.primary_location else None,
        name=c.name, description=c.description, origin=c.origin,
        species_composition=c.species_composition, government_type=c.government_type,
        leadership_structure=c.leadership_structure, social_hierarchy=c.social_hierarchy,
        culture=c.culture, traditions=c.traditions, customs=c.customs, language=c.language,
        religion_beliefs=c.religion_beliefs, technology_level=c.technology_level,
        military_structure=c.military_structure, economy=c.economy,
        political_ideology=c.political_ideology, historical_background=c.historical_background,
        major_achievements=c.major_achievements, major_conflicts=c.major_conflicts,
        current_condition=c.current_condition, status=c.status, tags=c.tags,
        cover_image_path=c.cover_image_path, canon_status=c.canon_status,
        locations=[{"link_id": lk.id, "id": lk.location.id, "name": lk.location.name, "location_type": lk.location.location_type, "notes": lk.notes} for lk in loc_links if lk.location],
        characters=[{"link_id": lk.id, "id": lk.character.id, "full_name": lk.character.full_name, "role_note": lk.role_note} for lk in ch_links if lk.character],
        created_at=c.created_at, updated_at=c.updated_at,
    )


def list_civilizations(
    db: Session,
    universe_id: int | None = None,
    location_id: int | None = None,
    status: str | None = None,
    technology_level: str | None = None,
    search: str | None = None,
    sort: str = "updated_desc",
) -> list[CivilizationRead]:
    stmt = select(Civilization).options(joinedload(Civilization.universe), joinedload(Civilization.primary_location))
    if universe_id is not None:
        stmt = stmt.where(Civilization.universe_id == universe_id)
    if location_id is not None:
        ids = select(LocationCivilization.civilization_id).where(LocationCivilization.location_id == location_id)
        stmt = stmt.where(or_(Civilization.primary_location_id == location_id, Civilization.id.in_(ids)))
    if status and status.strip():
        stmt = stmt.where(func.lower(Civilization.status) == status.strip().lower())
    if technology_level and technology_level.strip():
        stmt = stmt.where(Civilization.technology_level.ilike(f"%{technology_level.strip()}%"))
    if search and search.strip():
        p = f"%{search.strip()}%"
        stmt = stmt.where(or_(Civilization.name.ilike(p), Civilization.description.ilike(p), Civilization.tags.ilike(p), Civilization.culture.ilike(p)))
    order = Civilization.name.asc() if sort == "name_asc" else Civilization.updated_at.desc()
    return [_to_civ_read(db, r) for r in db.scalars(stmt.order_by(order, Civilization.id.desc())).all()]


def get_civilization(db: Session, civ_id: int) -> CivilizationRead | None:
    row = db.scalar(select(Civilization).options(joinedload(Civilization.universe), joinedload(Civilization.primary_location)).where(Civilization.id == civ_id))
    return _to_civ_read(db, row) if row else None


def create_civilization(db: Session, data: CivilizationCreate) -> CivilizationRead:
    now = utc_now()
    row = Civilization(created_at=now, updated_at=now, **data.model_dump())
    db.add(row)
    db.commit()
    return get_civilization(db, row.id)  # type: ignore[return-value]


def update_civilization(db: Session, civ_id: int, data: CivilizationUpdate) -> CivilizationRead | None:
    row = db.get(Civilization, civ_id)
    if row is None:
        return None
    dump = data.model_dump(exclude_unset=True)
    if dump.pop("unassign_universe", False):
        row.universe_id = None
    if dump.pop("clear_primary_location", False):
        row.primary_location_id = None
    for k, v in dump.items():
        if v is not None:
            setattr(row, k, v)
    row.updated_at = utc_now()
    db.commit()
    return get_civilization(db, civ_id)


def delete_civilization(db: Session, civ_id: int) -> bool:
    row = db.get(Civilization, civ_id)
    if row is None:
        return False
    cov = row.cover_image_path
    db.delete(row)
    db.commit()
    delete_cover_image_file(cov)
    return True


def set_civilization_cover(db: Session, civ_id: int, filename: str | None, content: bytes) -> CivilizationRead | None:
    row = db.get(Civilization, civ_id)
    if row is None:
        return None
    old = row.cover_image_path
    row.cover_image_path = validate_and_save_cover_image(filename, content)
    row.updated_at = utc_now()
    db.commit()
    if old and old != row.cover_image_path:
        delete_cover_image_file(old)
    return get_civilization(db, civ_id)


# ---------- Species ----------

def _to_species_read(db: Session, s: Species) -> SpeciesRead:
    loc_links = list(db.scalars(select(LocationSpecies).options(joinedload(LocationSpecies.location)).where(LocationSpecies.species_id == s.id)).all())
    ch_links = list(db.scalars(select(CharacterSpecies).options(joinedload(CharacterSpecies.character)).where(CharacterSpecies.species_id == s.id)).all())
    return SpeciesRead(
        id=s.id, universe_id=s.universe_id,
        universe_name=s.universe.name if s.universe else None,
        homeworld_id=s.homeworld_id,
        homeworld_name=s.homeworld.name if s.homeworld else None,
        name=s.name, alt_names=s.alt_names, classification=s.classification,
        description=s.description, origin=s.origin,
        physical_characteristics=s.physical_characteristics,
        biological_characteristics=s.biological_characteristics,
        lifespan=s.lifespan, reproduction_method=s.reproduction_method,
        abilities=s.abilities, weaknesses=s.weaknesses,
        intelligence_characteristics=s.intelligence_characteristics,
        behaviour=s.behaviour, culture=s.culture,
        evolutionary_history=s.evolutionary_history,
        population_info=s.population_info, status=s.status, tags=s.tags,
        image_path=s.image_path, additional_notes=s.additional_notes,
        canon_status=s.canon_status,
        locations=[{"link_id": lk.id, "id": lk.location.id, "name": lk.location.name, "location_type": lk.location.location_type, "notes": lk.notes} for lk in loc_links if lk.location],
        characters=[{"link_id": lk.id, "id": lk.character.id, "full_name": lk.character.full_name, "notes": lk.notes} for lk in ch_links if lk.character],
        created_at=s.created_at, updated_at=s.updated_at,
    )


def list_species(
    db: Session,
    universe_id: int | None = None,
    location_id: int | None = None,
    classification: str | None = None,
    status: str | None = None,
    search: str | None = None,
    sort: str = "updated_desc",
) -> list[SpeciesRead]:
    stmt = select(Species).options(joinedload(Species.universe), joinedload(Species.homeworld))
    if universe_id is not None:
        stmt = stmt.where(Species.universe_id == universe_id)
    if location_id is not None:
        ids = select(LocationSpecies.species_id).where(LocationSpecies.location_id == location_id)
        stmt = stmt.where(or_(Species.homeworld_id == location_id, Species.id.in_(ids)))
    if classification and classification.strip():
        stmt = stmt.where(Species.classification.ilike(f"%{classification.strip()}%"))
    if status and status.strip():
        stmt = stmt.where(func.lower(Species.status) == status.strip().lower())
    if search and search.strip():
        p = f"%{search.strip()}%"
        stmt = stmt.where(or_(Species.name.ilike(p), Species.alt_names.ilike(p), Species.description.ilike(p), Species.tags.ilike(p)))
    order = Species.name.asc() if sort == "name_asc" else Species.updated_at.desc()
    return [_to_species_read(db, r) for r in db.scalars(stmt.order_by(order, Species.id.desc())).all()]


def get_species(db: Session, species_id: int) -> SpeciesRead | None:
    row = db.scalar(select(Species).options(joinedload(Species.universe), joinedload(Species.homeworld)).where(Species.id == species_id))
    return _to_species_read(db, row) if row else None


def create_species(db: Session, data: SpeciesCreate) -> SpeciesRead:
    now = utc_now()
    row = Species(created_at=now, updated_at=now, **data.model_dump())
    db.add(row)
    db.commit()
    return get_species(db, row.id)  # type: ignore[return-value]


def update_species(db: Session, species_id: int, data: SpeciesUpdate) -> SpeciesRead | None:
    row = db.get(Species, species_id)
    if row is None:
        return None
    dump = data.model_dump(exclude_unset=True)
    if dump.pop("unassign_universe", False):
        row.universe_id = None
    if dump.pop("clear_homeworld", False):
        row.homeworld_id = None
    for k, v in dump.items():
        if v is not None:
            setattr(row, k, v)
    row.updated_at = utc_now()
    db.commit()
    return get_species(db, species_id)


def delete_species(db: Session, species_id: int) -> bool:
    row = db.get(Species, species_id)
    if row is None:
        return False
    img = row.image_path
    db.delete(row)
    db.commit()
    delete_cover_image_file(img)
    return True


def set_species_image(db: Session, species_id: int, filename: str | None, content: bytes) -> SpeciesRead | None:
    row = db.get(Species, species_id)
    if row is None:
        return None
    old = row.image_path
    row.image_path = validate_and_save_cover_image(filename, content)
    row.updated_at = utc_now()
    db.commit()
    if old and old != row.image_path:
        delete_cover_image_file(old)
    return get_species(db, species_id)


# ---------- Association Link Helpers ----------

def link_location_civ(db: Session, req: LinkLocationCivRequest) -> dict:
    if db.get(Location, req.location_id) is None or db.get(Civilization, req.civilization_id) is None:
        raise LookupError("Location or Civilization not found.")
    existing = db.scalar(select(LocationCivilization).where(LocationCivilization.location_id == req.location_id, LocationCivilization.civilization_id == req.civilization_id))
    if existing:
        raise ValueError("This civilization is already linked to that location.")
    row = LocationCivilization(location_id=req.location_id, civilization_id=req.civilization_id, notes=req.notes.strip(), created_at=utc_now())
    db.add(row)
    db.commit()
    return {"id": row.id, "message": "Linked civilization to location."}


def unlink_location_civ(db: Session, link_id: int) -> bool:
    row = db.get(LocationCivilization, link_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def link_location_species(db: Session, req: LinkLocationSpeciesRequest) -> dict:
    if db.get(Location, req.location_id) is None or db.get(Species, req.species_id) is None:
        raise LookupError("Location or Species not found.")
    existing = db.scalar(select(LocationSpecies).where(LocationSpecies.location_id == req.location_id, LocationSpecies.species_id == req.species_id))
    if existing:
        raise ValueError("This species is already linked to that location.")
    row = LocationSpecies(location_id=req.location_id, species_id=req.species_id, notes=req.notes.strip(), created_at=utc_now())
    db.add(row)
    db.commit()
    return {"id": row.id, "message": "Linked species to location."}


def unlink_location_species(db: Session, link_id: int) -> bool:
    row = db.get(LocationSpecies, link_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def link_character_location(db: Session, req: LinkCharacterLocationRequest) -> dict:
    if db.get(Character, req.character_id) is None or db.get(Location, req.location_id) is None:
        raise LookupError("Character or Location not found.")
    existing = db.scalar(select(CharacterLocation).where(
        CharacterLocation.character_id == req.character_id,
        CharacterLocation.location_id == req.location_id,
        CharacterLocation.relation_type == req.relation_type,
    ))
    if existing:
        raise ValueError("This character-location link already exists.")
    row = CharacterLocation(character_id=req.character_id, location_id=req.location_id, relation_type=req.relation_type.strip(), notes=req.notes.strip(), created_at=utc_now())
    db.add(row)
    db.commit()
    return {"id": row.id, "message": "Linked character to location."}


def unlink_character_location(db: Session, link_id: int) -> bool:
    row = db.get(CharacterLocation, link_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def link_character_species(db: Session, req: LinkCharacterSpeciesRequest) -> dict:
    if db.get(Character, req.character_id) is None or db.get(Species, req.species_id) is None:
        raise LookupError("Character or Species not found.")
    existing = db.scalar(select(CharacterSpecies).where(CharacterSpecies.character_id == req.character_id, CharacterSpecies.species_id == req.species_id))
    if existing:
        raise ValueError("This character is already linked to that species.")
    row = CharacterSpecies(character_id=req.character_id, species_id=req.species_id, notes=req.notes.strip(), created_at=utc_now())
    db.add(row)
    db.commit()
    return {"id": row.id, "message": "Linked character to species."}


def unlink_character_species(db: Session, link_id: int) -> bool:
    row = db.get(CharacterSpecies, link_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def link_character_civ(db: Session, req: LinkCharacterCivRequest) -> dict:
    if db.get(Character, req.character_id) is None or db.get(Civilization, req.civilization_id) is None:
        raise LookupError("Character or Civilization not found.")
    existing = db.scalar(select(CharacterCivilization).where(CharacterCivilization.character_id == req.character_id, CharacterCivilization.civilization_id == req.civilization_id))
    if existing:
        raise ValueError("This character is already linked to that civilization.")
    row = CharacterCivilization(character_id=req.character_id, civilization_id=req.civilization_id, role_note=req.role_note.strip(), created_at=utc_now())
    db.add(row)
    db.commit()
    return {"id": row.id, "message": "Linked character to civilization."}


def unlink_character_civ(db: Session, link_id: int) -> bool:
    row = db.get(CharacterCivilization, link_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def search_worlds(db: Session, q: str = "", universe_id: int | None = None, entity_type: str = "") -> list[dict[str, Any]]:
    query = (q or "").strip()
    pat = f"%{query}%" if query else None
    kind = (entity_type or "").strip().lower()
    results: list[dict[str, Any]] = []

    all_locs = {l.id: l for l in db.scalars(select(Location).options(joinedload(Location.universe))).all()}

    if kind in ("", "location", "planet", "dimension", "realm"):
        stmt = select(Location).options(joinedload(Location.universe))
        if universe_id is not None:
            stmt = stmt.where(Location.universe_id == universe_id)
        if kind in ("planet", "dimension", "realm"):
            stmt = stmt.where(func.lower(Location.location_type) == kind)
        if pat:
            stmt = stmt.where(or_(Location.name.ilike(pat), Location.description.ilike(pat), Location.tags.ilike(pat), Location.location_type.ilike(pat)))
        for l in db.scalars(stmt.limit(80)).all():
            crumbs = _build_breadcrumbs(l, all_locs)
            path_parts = [l.universe.name] if l.universe else []
            path_parts.extend(b.name for b in crumbs[:-1])
            results.append({
                "entity_type": "location",
                "display_type": l.location_type,
                "id": l.id,
                "name": l.name,
                "description": l.short_summary or l.description,
                "universe_name": l.universe.name if l.universe else None,
                "hierarchy_path": " › ".join(path_parts),
                "updated_at": l.updated_at.isoformat(),
            })

    if kind in ("", "civilization"):
        stmt = select(Civilization).options(joinedload(Civilization.universe))
        if universe_id is not None:
            stmt = stmt.where(Civilization.universe_id == universe_id)
        if pat:
            stmt = stmt.where(or_(Civilization.name.ilike(pat), Civilization.description.ilike(pat), Civilization.tags.ilike(pat)))
        for cv in db.scalars(stmt.limit(50)).all():
            results.append({
                "entity_type": "civilization", "display_type": "Civilization",
                "id": cv.id, "name": cv.name, "description": cv.description,
                "status": cv.status, "universe_name": cv.universe.name if cv.universe else None,
                "hierarchy_path": cv.universe.name if cv.universe else "",
                "updated_at": cv.updated_at.isoformat(),
            })

    if kind in ("", "species"):
        stmt = select(Species).options(joinedload(Species.universe))
        if universe_id is not None:
            stmt = stmt.where(Species.universe_id == universe_id)
        if pat:
            stmt = stmt.where(or_(Species.name.ilike(pat), Species.alt_names.ilike(pat), Species.description.ilike(pat), Species.tags.ilike(pat)))
        for sp in db.scalars(stmt.limit(50)).all():
            results.append({
                "entity_type": "species", "display_type": "Species",
                "id": sp.id, "name": sp.name, "description": sp.description,
                "status": sp.status, "universe_name": sp.universe.name if sp.universe else None,
                "hierarchy_path": sp.universe.name if sp.universe else "",
                "updated_at": sp.updated_at.isoformat(),
            })

    results.sort(key=lambda x: x["updated_at"], reverse=True)
    return results
