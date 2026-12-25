"""Lore Database & Canon Management REST API router (V0.5)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.lore import (
    ArtifactHistoryCreate,
    ArtifactHistoryRead,
    LoreAssociationCreate,
    LoreAssociationRead,
    LoreCategoryCreate,
    LoreCategoryRead,
    LoreCreate,
    LoreDetailRead,
    LoreReferenceCreate,
    LoreReferenceRead,
    LoreRelationshipCreate,
    LoreSummaryRead,
    LoreUpdate,
    LoreVersionRead,
)
from app.services import lore_service

router = APIRouter(prefix="/api", tags=["Lore Database"])


@router.get("/lore-categories", response_model=list[LoreCategoryRead])
def get_categories(db: Session = Depends(get_db)):
    return lore_service.list_categories(db)


@router.post("/lore-categories", response_model=LoreCategoryRead, status_code=status.HTTP_201_CREATED)
def post_category(payload: LoreCategoryCreate, db: Session = Depends(get_db)):
    try:
        return lore_service.create_category(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/lore", response_model=list[LoreSummaryRead])
def get_lore_list(
    search: str | None = Query(default=None, max_length=200),
    category: str | None = Query(default=None),
    universe_id: int | None = Query(default=None),
    canon_status: str | None = Query(default=None),
    sort: str = Query(default="updated_desc"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return lore_service.list_lore(db, search, category, universe_id, canon_status, sort, limit, offset)


@router.post("/lore", response_model=LoreDetailRead, status_code=status.HTTP_201_CREATED)
def post_lore(payload: LoreCreate, db: Session = Depends(get_db)):
    try:
        return lore_service.create_lore(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/lore/{lore_id}", response_model=LoreDetailRead)
def get_lore(lore_id: int, db: Session = Depends(get_db)):
    row = lore_service.get_lore_detail(db, lore_id)
    if row is None:
        raise HTTPException(status_code=404, detail="Lore entry not found.")
    return row


@router.patch("/lore/{lore_id}", response_model=LoreDetailRead)
def patch_lore(lore_id: int, payload: LoreUpdate, db: Session = Depends(get_db)):
    try:
        row = lore_service.update_lore(db, lore_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if row is None:
        raise HTTPException(status_code=404, detail="Lore entry not found.")
    return row


@router.delete("/lore/{lore_id}")
def delete_lore(lore_id: int, db: Session = Depends(get_db)):
    if not lore_service.delete_lore(db, lore_id):
        raise HTTPException(status_code=404, detail="Lore entry not found.")
    return {"message": "Lore entry deleted."}


@router.get("/lore/{lore_id}/versions", response_model=list[LoreVersionRead])
def get_versions(lore_id: int, db: Session = Depends(get_db)):
    return lore_service.list_versions(db, lore_id)


@router.post("/lore/{lore_id}/versions/{version_id}/restore", response_model=LoreDetailRead)
def post_restore_version(lore_id: int, version_id: int, db: Session = Depends(get_db)):
    try:
        return lore_service.restore_version(db, lore_id, version_id)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/lore/{lore_id}/relationships")
def post_relationship(lore_id: int, payload: LoreRelationshipCreate, db: Session = Depends(get_db)):
    try:
        return lore_service.add_relationship(db, lore_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/lore-relationships/{rel_id}")
def delete_relationship(rel_id: int, db: Session = Depends(get_db)):
    if not lore_service.delete_relationship(db, rel_id):
        raise HTTPException(status_code=404, detail="Relationship not found.")
    return {"message": "Relationship removed."}


@router.post("/lore/{lore_id}/references", response_model=LoreReferenceRead, status_code=status.HTTP_201_CREATED)
def post_reference(lore_id: int, payload: LoreReferenceCreate, db: Session = Depends(get_db)):
    try:
        return lore_service.add_reference(db, lore_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/lore-references/{ref_id}")
def delete_reference(ref_id: int, db: Session = Depends(get_db)):
    if not lore_service.delete_reference(db, ref_id):
        raise HTTPException(status_code=404, detail="Reference not found.")
    return {"message": "Reference removed."}


@router.post("/lore/{lore_id}/associations", response_model=LoreAssociationRead, status_code=status.HTTP_201_CREATED)
def post_association(lore_id: int, payload: LoreAssociationCreate, db: Session = Depends(get_db)):
    try:
        return lore_service.add_association(db, lore_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/lore-associations/{assoc_id}")
def delete_association(assoc_id: int, db: Session = Depends(get_db)):
    if not lore_service.delete_association(db, assoc_id):
        raise HTTPException(status_code=404, detail="Association not found.")
    return {"message": "Association removed."}


@router.post("/lore/{lore_id}/artifact-history", response_model=ArtifactHistoryRead, status_code=status.HTTP_201_CREATED)
def post_artifact_history(lore_id: int, payload: ArtifactHistoryCreate, db: Session = Depends(get_db)):
    try:
        return lore_service.add_artifact_history(db, lore_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/artifact-history/{event_id}")
def delete_artifact_history(event_id: int, db: Session = Depends(get_db)):
    if not lore_service.delete_artifact_history(db, event_id):
        raise HTTPException(status_code=404, detail="History event not found.")
    return {"message": "History event removed."}
