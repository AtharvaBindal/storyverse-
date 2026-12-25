"""REST API endpoints for Storyverse V0.9: Search & Continuity Engine."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

import app.config as config
from app.database import get_db
from app.schemas.continuity import (
    ContinuityIssueRead,
    ContinuityRunRead,
    ContinuityScanRequest,
    GlobalSearchResponse,
    IssueUpdateRequest,
    KnowledgeGraphResponse,
    PlotThreadCreate,
    PlotThreadLinkCreate,
    PlotThreadRead,
    PlotThreadUpdate,
)
from app.services import character_service, continuity_service, story_service

router = APIRouter(prefix="/api", tags=["Search & Continuity"])


@router.get("/continuity-meta")
def get_meta() -> dict:
    return {
        "categories": list(config.ISSUE_CATEGORIES),
        "severities": list(config.ISSUE_SEVERITIES),
        "confidences": list(config.ISSUE_CONFIDENCES),
        "statuses": list(config.ISSUE_STATUSES),
        "thread_categories": list(config.PLOT_THREAD_CATEGORIES),
        "thread_statuses": list(config.PLOT_THREAD_STATUSES),
    }


@router.get("/global-search", response_model=GlobalSearchResponse)
def global_search(
    q: str = Query(default=""),
    universe_id: int | None = Query(default=None),
    entity_type: str = Query(default=""),
    canon_status: str = Query(default=""),
    limit: int = Query(default=80, ge=1, le=250),
    db: Session = Depends(get_db),
):
    return continuity_service.global_search(db, q=q, universe_id=universe_id, entity_type=entity_type, canon_status=canon_status, limit=limit)


@router.post("/global-search/reindex")
def reindex_search(db: Session = Depends(get_db)):
    count = continuity_service.rebuild_global_search_index(db)
    return {"indexed": count}


@router.get("/knowledge-graph", response_model=KnowledgeGraphResponse)
def get_graph(
    focus_type: str = Query(default=""),
    focus_id: int | None = Query(default=None),
    max_nodes: int = Query(default=45, ge=5, le=150),
    db: Session = Depends(get_db),
):
    return continuity_service.get_knowledge_graph(db, focus_type=focus_type, focus_id=focus_id, max_nodes=max_nodes)


@router.post("/continuity/scan", response_model=ContinuityRunRead)
def run_scan(req: ContinuityScanRequest, db: Session = Depends(get_db)):
    return continuity_service.run_continuity_scan(db, req)


@router.get("/continuity/runs", response_model=list[ContinuityRunRead])
def list_runs(db: Session = Depends(get_db)):
    return continuity_service.list_runs(db)


@router.get("/continuity/issues", response_model=list[ContinuityIssueRead])
def list_issues(
    category: str = Query(default=""),
    severity: str = Query(default=""),
    status: str = Query(default=""),
    search: str = Query(default=""),
    db: Session = Depends(get_db),
):
    return continuity_service.list_issues(db, category=category, severity=severity, status=status, search=search)


@router.patch("/continuity/issues/{issue_id}", response_model=ContinuityIssueRead)
def update_issue(issue_id: int, req: IssueUpdateRequest, db: Session = Depends(get_db)):
    item = continuity_service.update_issue(db, issue_id, req)
    if item is None:
        raise HTTPException(status_code=404, detail="Continuity issue not found.")
    return item


@router.get("/continuity/character-report/{character_id}")
def get_char_report(character_id: int, db: Session = Depends(get_db)):
    rep = continuity_service.get_character_continuity_report(db, character_id)
    if rep is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return rep


@router.get("/continuity/canon-audit")
def get_canon_audit(db: Session = Depends(get_db)):
    return continuity_service.get_canon_audit(db)


@router.get("/continuity/impact")
def get_impact(entity_type: str = Query(...), entity_id: int = Query(...), db: Session = Depends(get_db)):
    return continuity_service.get_change_impact(db, entity_type=entity_type, entity_id=entity_id)


@router.get("/continuity/duplicates-orphans")
def get_dups_orphans(db: Session = Depends(get_db)):
    return continuity_service.detect_duplicates_and_orphans(db)


@router.get("/plot-threads", response_model=list[PlotThreadRead])
def list_threads(status: str = Query(default=""), category: str = Query(default=""), db: Session = Depends(get_db)):
    return continuity_service.list_plot_threads(db, status=status, category=category)


@router.post("/plot-threads", response_model=PlotThreadRead, status_code=201)
def create_thread(data: PlotThreadCreate, db: Session = Depends(get_db)):
    return continuity_service.create_plot_thread(db, data)


@router.patch("/plot-threads/{thread_id}", response_model=PlotThreadRead)
def update_thread(thread_id: int, data: PlotThreadUpdate, db: Session = Depends(get_db)):
    item = continuity_service.update_plot_thread(db, thread_id, data)
    if item is None:
        raise HTTPException(status_code=404, detail="Plot thread not found.")
    return item


@router.delete("/plot-threads/{thread_id}", status_code=204)
def delete_thread(thread_id: int, db: Session = Depends(get_db)):
    if not continuity_service.delete_plot_thread(db, thread_id):
        raise HTTPException(status_code=404, detail="Plot thread not found.")


@router.post("/plot-threads/{thread_id}/links", status_code=201)
def link_thread(thread_id: int, data: PlotThreadLinkCreate, db: Session = Depends(get_db)):
    try:
        return continuity_service.add_plot_thread_link(db, thread_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ==================== MASTER-AI-READY CONTEXT RETRIEVAL ====================


@router.get("/ai-context/character/{character_id}")
def get_ai_character_context(character_id: int, db: Session = Depends(get_db)):
    full = character_service.get_character_full(db, character_id)
    if full is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    report = continuity_service.get_character_continuity_report(db, character_id)
    return {"profile": full.model_dump(mode="json"), "continuity_report": report}


@router.get("/ai-context/chapter/{chapter_id}")
def get_ai_chapter_context(chapter_id: int, db: Session = Depends(get_db)):
    ch = story_service.get_chapter_detail(db, chapter_id)
    if ch is None:
        raise HTTPException(status_code=404, detail="Chapter not found.")
    cont = story_service.get_chapter_continuity(db, chapter_id)
    return {"chapter": ch.model_dump(mode="json"), "continuity": cont.model_dump(mode="json") if cont else None}
