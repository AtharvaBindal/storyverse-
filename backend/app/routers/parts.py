"""Part REST API router (V0.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.part import PartCreate, PartRead, PartReorderRequest, PartUpdate
from app.services import part_service

router = APIRouter(prefix="/api", tags=["Parts"])


@router.get("/parts", response_model=list[PartRead])
def list_parts(
    project_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=200),
    sort: str = Query(default="order_asc"),
    limit: int | None = Query(default=None, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[PartRead]:
    return part_service.list_parts(
        db,
        project_id=project_id,
        status=status_filter,
        search=search,
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.post("/parts", response_model=PartRead, status_code=status.HTTP_201_CREATED)
def create_part(payload: PartCreate, db: Session = Depends(get_db)) -> PartRead:
    try:
        return part_service.create_part(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/parts/{part_id}", response_model=PartRead)
def get_part(part_id: int, db: Session = Depends(get_db)) -> PartRead:
    part = part_service.get_part_read(db, part_id)
    if part is None:
        raise HTTPException(status_code=404, detail="Part not found.")
    return part


@router.patch("/parts/{part_id}", response_model=PartRead)
def update_part(
    part_id: int,
    payload: PartUpdate,
    db: Session = Depends(get_db),
) -> PartRead:
    part = part_service.update_part(db, part_id, payload)
    if part is None:
        raise HTTPException(status_code=404, detail="Part not found.")
    return part


@router.post("/projects/{project_id}/parts/reorder", response_model=list[PartRead])
def reorder_parts(
    project_id: int,
    payload: PartReorderRequest,
    db: Session = Depends(get_db),
) -> list[PartRead]:
    try:
        return part_service.reorder_parts(db, project_id, payload.part_ids)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/parts/{part_id}")
def delete_part(part_id: int, db: Session = Depends(get_db)) -> dict:
    deleted = part_service.delete_part(db, part_id)
    if deleted is None:
        raise HTTPException(status_code=404, detail="Part not found.")
    return {
        "deleted_part_id": deleted.id,
        "deleted_part_title": deleted.title,
        "message": f"Deleted part '{deleted.title}'.",
    }
