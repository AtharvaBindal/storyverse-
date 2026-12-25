"""REST API endpoints for Storyverse V0.8: Story & Chapter Manager."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import PlainTextResponse
from sqlalchemy.orm import Session

import app.config as config
from app.database import get_db
from app.schemas.story import (
    ChapterContentRead,
    ChapterContentSchema,
    ChapterContinuityResponse,
    ChapterCreate,
    ChapterDetailRead,
    ChapterTreatmentSchema,
    ChapterUpdate,
    ImportChapterTextRequest,
    ReorderIdsRequest,
    SceneCombineRequest,
    SceneCreate,
    SceneParticipantCreate,
    SceneParticipantRead,
    SceneRead,
    SceneSplitRequest,
    SceneUpdate,
    StoryEntityLinkCreate,
    StoryEntityLinkRead,
    StoryProgressResponse,
    StoryRevisionCreate,
    StoryRevisionRead,
    StructureLabelsSchema,
    TreatmentTemplateCreate,
    TreatmentTemplateRead,
)
from app.services import story_service

router = APIRouter(prefix="/api", tags=["Stories & Chapters"])


@router.get("/story-meta")
def get_story_meta() -> dict:
    return {
        "chapter_statuses": list(config.CHAPTER_STATUSES),
        "scene_statuses": list(config.SCENE_STATUSES),
        "scene_participant_roles": list(config.SCENE_PARTICIPANT_ROLES),
        "narrative_perspectives": list(config.NARRATIVE_PERSPECTIVES),
        "narrative_tenses": list(config.NARRATIVE_TENSES),
        "chronology_modes": list(config.CHRONOLOGY_MODES),
    }


@router.get("/projects/{project_id}/structure-labels", response_model=StructureLabelsSchema)
def get_labels(project_id: int, db: Session = Depends(get_db)):
    return story_service.get_structure_labels(db, project_id)


@router.put("/projects/{project_id}/structure-labels", response_model=StructureLabelsSchema)
def save_labels(project_id: int, data: StructureLabelsSchema, db: Session = Depends(get_db)):
    try:
        return story_service.save_structure_labels(db, project_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/story-progress", response_model=StoryProgressResponse)
def get_progress(
    project_id: int | None = Query(default=None),
    series_id: int | None = Query(default=None),
    db: Session = Depends(get_db),
):
    return story_service.get_story_progress(db, project_id=project_id, series_id=series_id)


@router.get("/treatment-templates", response_model=list[TreatmentTemplateRead])
def list_templates(db: Session = Depends(get_db)):
    return story_service.list_treatment_templates(db)


@router.post("/treatment-templates", response_model=TreatmentTemplateRead, status_code=201)
def create_template(data: TreatmentTemplateCreate, db: Session = Depends(get_db)):
    try:
        return story_service.create_treatment_template(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/treatment-templates/{template_id}", status_code=204)
def delete_template(template_id: int, db: Session = Depends(get_db)):
    if not story_service.delete_treatment_template(db, template_id):
        raise HTTPException(status_code=404, detail="Template not found.")


# ==================== CHAPTERS ====================


@router.get("/chapters")
def list_chapters(
    project_id: int | None = Query(default=None),
    part_id: int | None = Query(default=None),
    status: str = Query(default=""),
    canon_status: str = Query(default=""),
    timeline_id: int | None = Query(default=None),
    search: str = Query(default=""),
    sort: str = Query(default="number_asc"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return story_service.list_chapters(
        db, project_id=project_id, part_id=part_id, status=status,
        canon_status=canon_status, timeline_id=timeline_id, search=search,
        sort=sort, limit=limit, offset=offset,
    )


@router.post("/chapters", response_model=ChapterDetailRead, status_code=201)
def create_chapter(data: ChapterCreate, db: Session = Depends(get_db)):
    try:
        return story_service.create_chapter(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/chapters/reorder")
def reorder_chapters(req: ReorderIdsRequest, db: Session = Depends(get_db)):
    story_service.reorder_chapters(db, req.ids)
    return {"ok": True}


@router.post("/chapters/import-text")
def import_chapter_text(req: ImportChapterTextRequest, db: Session = Depends(get_db)):
    try:
        return story_service.import_chapter_text(db, req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/chapters/{chapter_id}", response_model=ChapterDetailRead)
def get_chapter(chapter_id: int, db: Session = Depends(get_db)):
    ch = story_service.get_chapter_detail(db, chapter_id)
    if ch is None:
        raise HTTPException(status_code=404, detail="Chapter not found.")
    return ch


@router.patch("/chapters/{chapter_id}", response_model=ChapterDetailRead)
def update_chapter(chapter_id: int, data: ChapterUpdate, db: Session = Depends(get_db)):
    ch = story_service.update_chapter(db, chapter_id, data)
    if ch is None:
        raise HTTPException(status_code=404, detail="Chapter not found.")
    return ch


@router.delete("/chapters/{chapter_id}", status_code=204)
def delete_chapter(chapter_id: int, db: Session = Depends(get_db)):
    if not story_service.delete_chapter(db, chapter_id):
        raise HTTPException(status_code=404, detail="Chapter not found.")


@router.put("/chapters/{chapter_id}/content", response_model=ChapterContentRead)
def save_chapter_content(chapter_id: int, data: ChapterContentSchema, db: Session = Depends(get_db)):
    try:
        return story_service.save_chapter_content(db, chapter_id, data)
    except story_service.AutosaveConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/chapters/{chapter_id}/treatment", response_model=ChapterTreatmentSchema)
def save_chapter_treatment(chapter_id: int, data: ChapterTreatmentSchema, db: Session = Depends(get_db)):
    try:
        return story_service.save_chapter_treatment(db, chapter_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/chapters/{chapter_id}/continuity", response_model=ChapterContinuityResponse)
def get_continuity(chapter_id: int, db: Session = Depends(get_db)):
    res = story_service.get_chapter_continuity(db, chapter_id)
    if res is None:
        raise HTTPException(status_code=404, detail="Chapter not found.")
    return res


@router.get("/chapters/{chapter_id}/export")
def export_chapter(chapter_id: int, db: Session = Depends(get_db)):
    try:
        filename, content = story_service.export_chapter_markdown(db, chapter_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return PlainTextResponse(content, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


@router.get("/projects/{project_id}/export-manuscript")
def export_book(project_id: int, part_id: int | None = Query(default=None), db: Session = Depends(get_db)):
    try:
        filename, content = story_service.export_book_markdown(db, project_id, part_id=part_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return PlainTextResponse(content, headers={"Content-Disposition": f'attachment; filename="{filename}"'})


# ==================== SCENES ====================


@router.post("/chapters/{chapter_id}/scenes", response_model=SceneRead, status_code=201)
def create_scene(chapter_id: int, data: SceneCreate, db: Session = Depends(get_db)):
    try:
        return story_service.create_scene(db, chapter_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/scenes/reorder")
def reorder_scenes(req: ReorderIdsRequest, db: Session = Depends(get_db)):
    story_service.reorder_scenes(db, req.ids)
    return {"ok": True}


@router.patch("/scenes/{scene_id}", response_model=SceneRead)
def update_scene(scene_id: int, data: SceneUpdate, db: Session = Depends(get_db)):
    try:
        sc = story_service.update_scene(db, scene_id, data)
    except story_service.AutosaveConflictError as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    if sc is None:
        raise HTTPException(status_code=404, detail="Scene not found.")
    return sc


@router.delete("/scenes/{scene_id}", status_code=204)
def delete_scene(scene_id: int, db: Session = Depends(get_db)):
    if not story_service.delete_scene(db, scene_id):
        raise HTTPException(status_code=404, detail="Scene not found.")


@router.post("/scenes/{scene_id}/duplicate", response_model=SceneRead, status_code=201)
def dup_scene(scene_id: int, db: Session = Depends(get_db)):
    try:
        return story_service.duplicate_scene(db, scene_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/scenes/{scene_id}/split", response_model=list[SceneRead])
def split_scene(scene_id: int, req: SceneSplitRequest, db: Session = Depends(get_db)):
    try:
        return story_service.split_scene(db, scene_id, req.split_index, req.new_title)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/scenes/{scene_id}/combine", response_model=SceneRead)
def combine_scenes(scene_id: int, req: SceneCombineRequest, db: Session = Depends(get_db)):
    try:
        return story_service.combine_scenes(db, scene_id, req.other_scene_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/scenes/{scene_id}/participants", response_model=SceneParticipantRead, status_code=201)
def add_scene_participant(scene_id: int, data: SceneParticipantCreate, db: Session = Depends(get_db)):
    try:
        return story_service.add_scene_participant(db, scene_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/scene-participants/{part_id}", status_code=204)
def delete_scene_participant(part_id: int, db: Session = Depends(get_db)):
    if not story_service.delete_scene_participant(db, part_id):
        raise HTTPException(status_code=404, detail="Scene participant not found.")


# ==================== ENTITY LINKS & REVISIONS ====================


@router.post("/story-links", response_model=StoryEntityLinkRead, status_code=201)
def add_link(data: StoryEntityLinkCreate, db: Session = Depends(get_db)):
    try:
        return story_service.add_entity_link(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/story-links/{link_id}", status_code=204)
def delete_link(link_id: int, db: Session = Depends(get_db)):
    if not story_service.delete_entity_link(db, link_id):
        raise HTTPException(status_code=404, detail="Link not found.")


@router.get("/revisions", response_model=list[StoryRevisionRead])
def list_revs(scope_type: str = Query(...), scope_id: int = Query(...), db: Session = Depends(get_db)):
    return story_service.list_revisions(db, scope_type, scope_id)


@router.post("/revisions", response_model=StoryRevisionRead, status_code=201)
def create_rev(data: StoryRevisionCreate, db: Session = Depends(get_db)):
    try:
        return story_service.save_revision(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/revisions/compare")
def compare_revs(a: int = Query(...), b: int = Query(...), db: Session = Depends(get_db)):
    try:
        return story_service.compare_revisions(db, a, b)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/revisions/{revision_id}/restore")
def restore_rev(revision_id: int, db: Session = Depends(get_db)):
    try:
        return story_service.restore_revision(db, revision_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
