"""Unified cross-hierarchy search API router (V0.2)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.search import SearchResponse
from app.services.search_service import unified_search

router = APIRouter(prefix="/api/search", tags=["Search"])


@router.get("", response_model=SearchResponse)
def search_all(
    q: str = Query(default="", max_length=200),
    universe_id: int | None = Query(default=None),
    series_id: int | None = Query(default=None),
    entity_type: str | None = Query(default=None),
    project_type: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    sort: str = Query(default="updated_desc"),
    limit: int = Query(default=80, ge=1, le=300),
    db: Session = Depends(get_db),
) -> SearchResponse:
    return unified_search(
        db,
        q=q,
        universe_id=universe_id,
        series_id=series_id,
        entity_type=entity_type,
        project_type=project_type,
        status=status_filter,
        sort=sort,
        limit=limit,
    )
