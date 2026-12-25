"""Project / Book REST API router (V0.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.config import MAX_COVER_IMAGE_BYTES
from app.database import get_db
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.services import project_service

router = APIRouter(prefix="/api/projects", tags=["Projects"])


@router.get("", response_model=list[ProjectRead])
def list_projects(
    universe_id: int | None = Query(default=None),
    unassigned_only: bool = Query(default=False),
    series_id: int | None = Query(default=None),
    standalone_only: bool = Query(default=False),
    project_type: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=200),
    sort: str = Query(default="updated_desc"),
    limit: int | None = Query(default=None, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> list[ProjectRead]:
    return project_service.list_projects(
        db,
        universe_id=universe_id,
        unassigned_only=unassigned_only,
        series_id=series_id,
        standalone_only=standalone_only,
        project_type=project_type,
        status=status_filter,
        search=search,
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=ProjectRead, status_code=status.HTTP_201_CREATED)
def create_project(
    payload: ProjectCreate,
    db: Session = Depends(get_db),
) -> ProjectRead:
    try:
        return project_service.create_project(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{project_id}", response_model=ProjectRead)
def get_project(
    project_id: int,
    touch: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> ProjectRead:
    project = project_service.get_project_read(db, project_id, touch_accessed=touch)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.patch("/{project_id}", response_model=ProjectRead)
def update_project(
    project_id: int,
    payload: ProjectUpdate,
    db: Session = Depends(get_db),
) -> ProjectRead:
    try:
        project = project_service.update_project(db, project_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.post("/{project_id}/cover", response_model=ProjectRead)
async def upload_project_cover(
    project_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> ProjectRead:
    content = await file.read(MAX_COVER_IMAGE_BYTES + 1)
    try:
        project = project_service.set_project_cover(db, project_id, file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.delete("/{project_id}/cover", response_model=ProjectRead)
def delete_project_cover(project_id: int, db: Session = Depends(get_db)) -> ProjectRead:
    project = project_service.remove_project_cover(db, project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return project


@router.delete("/{project_id}")
def delete_project(
    project_id: int,
    db: Session = Depends(get_db),
) -> dict:
    deleted = project_service.delete_project(db, project_id)
    if deleted is None:
        raise HTTPException(status_code=404, detail="Project not found.")
    return {
        "deleted_project_id": deleted.id,
        "deleted_project_title": deleted.title,
        "deleted_parts": deleted.part_count,
        "message": (
            f"Deleted project '{deleted.title}' and its {deleted.part_count} part(s)."
            if deleted.part_count
            else f"Deleted project '{deleted.title}'."
        ),
    }
