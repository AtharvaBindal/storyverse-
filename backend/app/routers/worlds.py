"""World Builder REST API router (V0.4)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.config import MAX_COVER_IMAGE_BYTES
from app.database import get_db
from app.schemas.world import (
    CivilizationCreate,
    CivilizationRead,
    CivilizationUpdate,
    LinkCharacterCivRequest,
    LinkCharacterLocationRequest,
    LinkCharacterSpeciesRequest,
    LinkLocationCivRequest,
    LinkLocationSpeciesRequest,
    LocationCreate,
    LocationDeleteRequest,
    LocationDetailRead,
    LocationReorderRequest,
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
from app.services import world_service

router = APIRouter(prefix="/api", tags=["World Builder"])


# ---------- Location Types ----------

@router.get("/location-types", response_model=list[LocationTypeRead])
def get_location_types(db: Session = Depends(get_db)):
    return world_service.list_location_types(db)


@router.post("/location-types", response_model=LocationTypeRead, status_code=status.HTTP_201_CREATED)
def post_location_type(payload: LocationTypeCreate, db: Session = Depends(get_db)):
    try:
        return world_service.create_location_type(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ---------- Locations & Tree ----------

@router.get("/locations", response_model=list[LocationSummaryRead])
def get_locations(
    universe_id: int | None = Query(default=None),
    parent_location_id: int | None = Query(default=None),
    location_type: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
    sort: str = Query(default="updated_desc"),
    limit: int = Query(default=200, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return world_service.list_locations(db, universe_id, parent_location_id, location_type, search, sort, limit, offset)


@router.get("/locations/tree", response_model=list[LocationTreeNode])
def get_locations_tree(universe_id: int | None = Query(default=None), db: Session = Depends(get_db)):
    return world_service.get_location_tree(db, universe_id)


@router.post("/locations", response_model=LocationDetailRead, status_code=status.HTTP_201_CREATED)
def post_location(payload: LocationCreate, db: Session = Depends(get_db)):
    try:
        return world_service.create_location(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/locations/reorder")
def post_reorder_locations(payload: LocationReorderRequest, db: Session = Depends(get_db)):
    return {"ordered_ids": world_service.reorder_locations(db, payload.location_ids)}


@router.get("/locations/{location_id}", response_model=LocationDetailRead)
def get_location(location_id: int, touch: bool = Query(default=False), db: Session = Depends(get_db)):
    loc = world_service.get_location_detail(db, location_id, touch_accessed=touch)
    if loc is None:
        raise HTTPException(status_code=404, detail="Location not found.")
    return loc


@router.patch("/locations/{location_id}", response_model=LocationDetailRead)
def patch_location(location_id: int, payload: LocationUpdate, db: Session = Depends(get_db)):
    try:
        loc = world_service.update_location(db, location_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if loc is None:
        raise HTTPException(status_code=404, detail="Location not found.")
    return loc


@router.delete("/locations/{location_id}")
def delete_location(location_id: int, payload: LocationDeleteRequest, db: Session = Depends(get_db)):
    try:
        return world_service.delete_location_safely(db, location_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/locations/{location_id}/cover", response_model=LocationDetailRead)
async def upload_location_cover(location_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await file.read(MAX_COVER_IMAGE_BYTES + 1)
    try:
        loc = world_service.set_location_cover(db, location_id, file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if loc is None:
        raise HTTPException(status_code=404, detail="Location not found.")
    return loc


@router.delete("/locations/{location_id}/cover", response_model=LocationDetailRead)
def remove_location_cover(location_id: int, db: Session = Depends(get_db)):
    loc = world_service.remove_location_cover(db, location_id)
    if loc is None:
        raise HTTPException(status_code=404, detail="Location not found.")
    return loc


@router.put("/locations/{location_id}/planet-details", response_model=PlanetDetailsSchema)
def put_planet_details(location_id: int, payload: PlanetDetailsSchema, db: Session = Depends(get_db)):
    try:
        return world_service.save_planet_details(db, location_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ---------- Visual Maps & Markers ----------

@router.post("/locations/{location_id}/maps", response_model=MapAssetRead, status_code=status.HTTP_201_CREATED)
async def post_map_asset(
    location_id: int,
    title: str = Form(default="World Map"),
    map_type: str = Form(default="Custom Map"),
    notes: str = Form(default=""),
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    content = await file.read(MAX_COVER_IMAGE_BYTES + 1)
    try:
        return world_service.upload_map_asset(db, location_id, title, map_type, notes, file.filename, content)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/maps/{map_id}")
def delete_map(map_id: int, db: Session = Depends(get_db)):
    if not world_service.delete_map_asset(db, map_id):
        raise HTTPException(status_code=404, detail="Map not found.")
    return {"message": "Map deleted."}


@router.post("/maps/{map_id}/markers", response_model=MapMarkerRead, status_code=status.HTTP_201_CREATED)
def post_map_marker(map_id: int, payload: MapMarkerCreate, db: Session = Depends(get_db)):
    try:
        return world_service.add_map_marker(db, map_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/map-markers/{marker_id}")
def delete_marker(marker_id: int, db: Session = Depends(get_db)):
    if not world_service.delete_map_marker(db, marker_id):
        raise HTTPException(status_code=404, detail="Marker not found.")
    return {"message": "Marker removed."}


# ---------- Civilizations ----------

@router.get("/civilizations", response_model=list[CivilizationRead])
def get_civilizations(
    universe_id: int | None = Query(default=None),
    location_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    technology_level: str | None = Query(default=None),
    search: str | None = Query(default=None, max_length=200),
    sort: str = Query(default="updated_desc"),
    db: Session = Depends(get_db),
):
    return world_service.list_civilizations(db, universe_id, location_id, status_filter, technology_level, search, sort)


@router.post("/civilizations", response_model=CivilizationRead, status_code=status.HTTP_201_CREATED)
def post_civilization(payload: CivilizationCreate, db: Session = Depends(get_db)):
    return world_service.create_civilization(db, payload)


@router.get("/civilizations/{civ_id}", response_model=CivilizationRead)
def get_civilization(civ_id: int, db: Session = Depends(get_db)):
    row = world_service.get_civilization(db, civ_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Civilization not found.")
    return row


@router.patch("/civilizations/{civ_id}", response_model=CivilizationRead)
def patch_civilization(civ_id: int, payload: CivilizationUpdate, db: Session = Depends(get_db)):
    row = world_service.update_civilization(db, civ_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Civilization not found.")
    return row


@router.delete("/civilizations/{civ_id}")
def delete_civilization(civ_id: int, db: Session = Depends(get_db)):
    if not world_service.delete_civilization(db, civ_id):
        raise HTTPException(status_code=404, detail="Civilization not found.")
    return {"message": "Civilization deleted."}


@router.post("/civilizations/{civ_id}/cover", response_model=CivilizationRead)
async def upload_civ_cover(civ_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await file.read(MAX_COVER_IMAGE_BYTES + 1)
    try:
        row = world_service.set_civilization_cover(db, civ_id, file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Civilization not found.")
    return row


# ---------- Species ----------

@router.get("/species", response_model=list[SpeciesRead])
def get_species_list(
    universe_id: int | None = Query(default=None),
    location_id: int | None = Query(default=None),
    classification: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=200),
    sort: str = Query(default="updated_desc"),
    db: Session = Depends(get_db),
):
    return world_service.list_species(db, universe_id, location_id, classification, status_filter, search, sort)


@router.post("/species", response_model=SpeciesRead, status_code=status.HTTP_201_CREATED)
def post_species(payload: SpeciesCreate, db: Session = Depends(get_db)):
    return world_service.create_species(db, payload)


@router.get("/species/{species_id}", response_model=SpeciesRead)
def get_species(species_id: int, db: Session = Depends(get_db)):
    row = world_service.get_species(db, species_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Species not found.")
    return row


@router.patch("/species/{species_id}", response_model=SpeciesRead)
def patch_species(species_id: int, payload: SpeciesUpdate, db: Session = Depends(get_db)):
    row = world_service.update_species(db, species_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Species not found.")
    return row


@router.delete("/species/{species_id}")
def delete_species(species_id: int, db: Session = Depends(get_db)):
    if not world_service.delete_species(db, species_id):
        raise HTTPException(status_code=404, detail="Species not found.")
    return {"message": "Species deleted."}


@router.post("/species/{species_id}/image", response_model=SpeciesRead)
async def upload_species_image(species_id: int, file: UploadFile = File(...), db: Session = Depends(get_db)):
    content = await file.read(MAX_COVER_IMAGE_BYTES + 1)
    try:
        row = world_service.set_species_image(db, species_id, file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Species not found.")
    return row


# ---------- Association Links ----------

@router.post("/world-links/location-civilization")
def post_loc_civ(payload: LinkLocationCivRequest, db: Session = Depends(get_db)):
    try:
        return world_service.link_location_civ(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/world-links/location-civilization/{link_id}")
def delete_loc_civ(link_id: int, db: Session = Depends(get_db)):
    if not world_service.unlink_location_civ(db, link_id):
        raise HTTPException(status_code=404, detail="Link not found.")
    return {"message": "Link removed."}


@router.post("/world-links/location-species")
def post_loc_species(payload: LinkLocationSpeciesRequest, db: Session = Depends(get_db)):
    try:
        return world_service.link_location_species(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/world-links/location-species/{link_id}")
def delete_loc_species(link_id: int, db: Session = Depends(get_db)):
    if not world_service.unlink_location_species(db, link_id):
        raise HTTPException(status_code=404, detail="Link not found.")
    return {"message": "Link removed."}


@router.post("/world-links/character-location")
def post_char_loc(payload: LinkCharacterLocationRequest, db: Session = Depends(get_db)):
    try:
        return world_service.link_character_location(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/world-links/character-location/{link_id}")
def delete_char_loc(link_id: int, db: Session = Depends(get_db)):
    if not world_service.unlink_character_location(db, link_id):
        raise HTTPException(status_code=404, detail="Link not found.")
    return {"message": "Link removed."}


@router.post("/world-links/character-species")
def post_char_species(payload: LinkCharacterSpeciesRequest, db: Session = Depends(get_db)):
    try:
        return world_service.link_character_species(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/world-links/character-species/{link_id}")
def delete_char_species(link_id: int, db: Session = Depends(get_db)):
    if not world_service.unlink_character_species(db, link_id):
        raise HTTPException(status_code=404, detail="Link not found.")
    return {"message": "Link removed."}


@router.post("/world-links/character-civilization")
def post_char_civ(payload: LinkCharacterCivRequest, db: Session = Depends(get_db)):
    try:
        return world_service.link_character_civ(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/world-links/character-civilization/{link_id}")
def delete_char_civ(link_id: int, db: Session = Depends(get_db)):
    if not world_service.unlink_character_civ(db, link_id):
        raise HTTPException(status_code=404, detail="Link not found.")
    return {"message": "Link removed."}


# ---------- Global World Search ----------

@router.get("/world-search")
def search_worlds_endpoint(
    q: str = Query(default="", max_length=200),
    universe_id: int | None = Query(default=None),
    entity_type: str = Query(default=""),
    db: Session = Depends(get_db),
):
    items = world_service.search_worlds(db, q=q, universe_id=universe_id, entity_type=entity_type)
    return {"query": q, "total": len(items), "items": items}
