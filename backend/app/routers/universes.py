"""Universe REST API router (V0.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.config import MAX_COVER_IMAGE_BYTES
from app.database import get_db
from app.schemas.universe import (
    UniverseCreate,
    UniverseDeleteRequest,
    UniverseDeleteResponse,
    UniverseRead,
    UniverseTreeResponse,
    UniverseUpdate,
)
from app.services import universe_service

router = APIRouter(prefix="/api/universes", tags=["Universes"])


@router.get("", response_model=list[UniverseRead])
def list_universes(
    search: str | None = Query(default=None, max_length=200),
    sort: str = Query(default="updated_desc"),
    limit: int | None = Query(default=None, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[UniverseRead]:
    return universe_service.list_universes(db, search=search, sort=sort, limit=limit, offset=offset)


@router.post("", response_model=UniverseRead, status_code=status.HTTP_201_CREATED)
def create_universe(
    payload: UniverseCreate,
    db: Session = Depends(get_db),
) -> UniverseRead:
    return universe_service.create_universe(db, payload)


@router.get("/{universe_id}", response_model=UniverseRead)
def get_universe(
    universe_id: int,
    touch: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> UniverseRead:
    universe = universe_service.get_universe_read(db, universe_id, touch_accessed=touch)
    if universe is None:
        raise HTTPException(status_code=404, detail="Universe not found.")
    return universe


@router.get("/{universe_id}/tree", response_model=UniverseTreeResponse)
def get_universe_tree(
    universe_id: int,
    db: Session = Depends(get_db),
) -> UniverseTreeResponse:
    tree = universe_service.get_universe_tree(db, universe_id)
    if tree is None:
        raise HTTPException(status_code=404, detail="Universe not found.")
    return tree


@router.patch("/{universe_id}", response_model=UniverseRead)
def update_universe(
    universe_id: int,
    payload: UniverseUpdate,
    db: Session = Depends(get_db),
) -> UniverseRead:
    universe = universe_service.update_universe(db, universe_id, payload)
    if universe is None:
        raise HTTPException(status_code=404, detail="Universe not found.")
    return universe


@router.post("/{universe_id}/cover", response_model=UniverseRead)
async def upload_universe_cover(
    universe_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> UniverseRead:
    content = await file.read(MAX_COVER_IMAGE_BYTES + 1)
    try:
        universe = universe_service.set_universe_cover(db, universe_id, file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if universe is None:
        raise HTTPException(status_code=404, detail="Universe not found.")
    return universe


@router.delete("/{universe_id}/cover", response_model=UniverseRead)
def delete_universe_cover(
    universe_id: int,
    db: Session = Depends(get_db),
) -> UniverseRead:
    universe = universe_service.remove_universe_cover(db, universe_id)
    if universe is None:
        raise HTTPException(status_code=404, detail="Universe not found.")
    return universe


@router.delete("/{universe_id}", response_model=UniverseDeleteResponse)
def delete_universe(
    universe_id: int,
    payload: UniverseDeleteRequest,
    db: Session = Depends(get_db),
) -> UniverseDeleteResponse:
    try:
        return universe_service.delete_universe_safely(db, universe_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
