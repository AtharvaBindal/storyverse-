"""Series REST API router (V0.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.config import MAX_COVER_IMAGE_BYTES
from app.database import get_db
from app.schemas.project import ProjectRead
from app.schemas.series import (
    SeriesAttachBookRequest,
    SeriesBookReorderRequest,
    SeriesCreate,
    SeriesDeleteRequest,
    SeriesDeleteResponse,
    SeriesRead,
    SeriesUpdate,
)
from app.services import project_service, series_service

router = APIRouter(prefix="/api/series", tags=["Series"])


@router.get("", response_model=list[SeriesRead])
def list_series(
    universe_id: int | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=200),
    sort: str = Query(default="order_asc"),
    limit: int | None = Query(default=None, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[SeriesRead]:
    return series_service.list_series(
        db,
        universe_id=universe_id,
        status=status_filter,
        search=search,
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=SeriesRead, status_code=status.HTTP_201_CREATED)
def create_series(payload: SeriesCreate, db: Session = Depends(get_db)) -> SeriesRead:
    try:
        return series_service.create_series(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{series_id}", response_model=SeriesRead)
def get_series(
    series_id: int,
    touch: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> SeriesRead:
    series = series_service.get_series_read(db, series_id, touch_accessed=touch)
    if series is None:
        raise HTTPException(status_code=404, detail="Series not found.")
    return series


@router.patch("/{series_id}", response_model=SeriesRead)
def update_series(
    series_id: int,
    payload: SeriesUpdate,
    db: Session = Depends(get_db),
) -> SeriesRead:
    try:
        series = series_service.update_series(db, series_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if series is None:
        raise HTTPException(status_code=404, detail="Series not found.")
    return series


@router.post("/{series_id}/cover", response_model=SeriesRead)
async def upload_series_cover(
    series_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> SeriesRead:
    content = await file.read(MAX_COVER_IMAGE_BYTES + 1)
    try:
        series = series_service.set_series_cover(db, series_id, file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if series is None:
        raise HTTPException(status_code=404, detail="Series not found.")
    return series


@router.delete("/{series_id}/cover", response_model=SeriesRead)
def delete_series_cover(series_id: int, db: Session = Depends(get_db)) -> SeriesRead:
    series = series_service.remove_series_cover(db, series_id)
    if series is None:
        raise HTTPException(status_code=404, detail="Series not found.")
    return series


@router.post("/{series_id}/books/attach", response_model=ProjectRead)
def attach_book(
    series_id: int,
    payload: SeriesAttachBookRequest,
    db: Session = Depends(get_db),
) -> ProjectRead:
    try:
        proj = series_service.attach_book_to_series(db, series_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return project_service.get_project_read(db, proj.id)  # type: ignore[return-value]


@router.post("/{series_id}/books/reorder", response_model=list[ProjectRead])
def reorder_books(
    series_id: int,
    payload: SeriesBookReorderRequest,
    db: Session = Depends(get_db),
) -> list[ProjectRead]:
    try:
        series_service.reorder_series_books(db, series_id, payload.project_ids)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return project_service.list_projects(db, series_id=series_id, sort="book_order")


@router.delete("/{series_id}", response_model=SeriesDeleteResponse)
def delete_series(
    series_id: int,
    payload: SeriesDeleteRequest,
    db: Session = Depends(get_db),
) -> SeriesDeleteResponse:
    try:
        return series_service.delete_series_safely(db, series_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
