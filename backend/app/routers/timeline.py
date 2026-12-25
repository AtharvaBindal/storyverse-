"""REST API endpoints for Storyverse V0.7: Timeline & Temporal Canon."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

import app.config as config
from app.database import get_db
from app.schemas.timeline import (
    CharacterTimelineSummary,
    ChronologySourceCreate,
    ChronologySourceRead,
    ChronologyWarning,
    EventCreate,
    EventDetailRead,
    EventParticipantCreate,
    EventParticipantRead,
    EventRelationshipCreate,
    EventRelationshipRead,
    EventTimestampCreate,
    EventTimestampRead,
    EventUpdate,
    ExperiencedTimeRead,
    ExperiencedTimeUpsert,
    KnowledgeRecordCreate,
    KnowledgeRecordRead,
    TimeConversionCreate,
    TimeConversionRead,
    TimeConvertCalcRequest,
    TimeConvertCalcResponse,
    TimelineCompareResponse,
    TimelineCreate,
    TimelineRead,
    TimelineUpdate,
    TimeSystemCreate,
    TimeSystemRead,
    TimeSystemUpdate,
    TimeUnitCreate,
    TimeUnitRead,
)
from app.services import timeline_service

router = APIRouter(prefix="/api", tags=["Timeline & Temporal Canon"])


class BranchTimelineRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    origin_event_id: int | None = None
    origin_note: str = ""


class AssignTimelineEventRequest(BaseModel):
    event_id: int
    display_note: str = ""


@router.get("/timeline-meta")
def get_timeline_meta() -> dict:
    return {
        "time_system_scopes": list(config.TIME_SYSTEM_SCOPES),
        "calendar_types": list(config.CALENDAR_TYPES),
        "temporal_conditions": list(config.TEMPORAL_CONDITIONS),
        "conversion_modes": list(config.CONVERSION_MODES),
        "timeline_types": list(config.TIMELINE_TYPES),
        "timeline_statuses": list(config.TIMELINE_STATUSES),
        "event_categories": list(config.EVENT_CATEGORIES),
        "duration_types": list(config.EVENT_DURATION_TYPES),
        "precision_levels": list(config.DATE_PRECISION_LEVELS),
        "clock_roles": list(config.CLOCK_ROLES),
        "participant_roles": list(config.EVENT_PARTICIPANT_ROLES),
        "event_relation_types": list(config.EVENT_RELATION_TYPES),
        "knowledge_methods": list(config.KNOWLEDGE_METHODS),
        "knowledge_accuracy": list(config.KNOWLEDGE_ACCURACY),
        "knowledge_completeness": list(config.KNOWLEDGE_COMPLETENESS),
    }


# ==================== TIME SYSTEMS ====================


@router.get("/time-systems", response_model=list[TimeSystemRead])
def list_time_systems(universe_id: int | None = Query(default=None), db: Session = Depends(get_db)):
    return timeline_service.list_time_systems(db, universe_id=universe_id)


@router.post("/time-systems", response_model=TimeSystemRead, status_code=201)
def create_time_system(data: TimeSystemCreate, db: Session = Depends(get_db)):
    return timeline_service.create_time_system(db, data)


@router.patch("/time-systems/{ts_id}", response_model=TimeSystemRead)
def update_time_system(ts_id: int, data: TimeSystemUpdate, db: Session = Depends(get_db)):
    item = timeline_service.update_time_system(db, ts_id, data)
    if item is None:
        raise HTTPException(status_code=404, detail="Time system not found.")
    return item


@router.delete("/time-systems/{ts_id}", status_code=204)
def delete_time_system(ts_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_time_system(db, ts_id):
        raise HTTPException(status_code=404, detail="Time system not found.")


@router.post("/time-systems/{ts_id}/units", response_model=TimeUnitRead, status_code=201)
def add_time_unit(ts_id: int, data: TimeUnitCreate, db: Session = Depends(get_db)):
    try:
        return timeline_service.add_time_unit(db, ts_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/time-units/{unit_id}", status_code=204)
def delete_time_unit(unit_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_time_unit(db, unit_id):
        raise HTTPException(status_code=404, detail="Time unit not found.")


# ==================== CONVERSIONS ====================


@router.get("/time-conversions", response_model=list[TimeConversionRead])
def list_conversions(db: Session = Depends(get_db)):
    return timeline_service.list_conversions(db)


@router.post("/time-conversions", response_model=TimeConversionRead, status_code=201)
def create_conversion(data: TimeConversionCreate, db: Session = Depends(get_db)):
    try:
        return timeline_service.create_conversion(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/time-conversions/{conv_id}", status_code=204)
def delete_conversion(conv_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_conversion(db, conv_id):
        raise HTTPException(status_code=404, detail="Time conversion not found.")


@router.post("/time-conversions/calculate", response_model=TimeConvertCalcResponse)
def calc_conversion(req: TimeConvertCalcRequest, db: Session = Depends(get_db)):
    try:
        return timeline_service.calculate_conversion(db, req)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ==================== TIMELINES ====================


@router.get("/timelines", response_model=list[TimelineRead])
def list_timelines(universe_id: int | None = Query(default=None), db: Session = Depends(get_db)):
    return timeline_service.list_timelines(db, universe_id=universe_id)


@router.post("/timelines", response_model=TimelineRead, status_code=201)
def create_timeline(data: TimelineCreate, db: Session = Depends(get_db)):
    return timeline_service.create_timeline(db, data)


@router.get("/timelines/compare", response_model=TimelineCompareResponse)
def compare_timelines(a: int = Query(...), b: int = Query(...), db: Session = Depends(get_db)):
    try:
        return timeline_service.compare_timelines(db, a, b)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/timelines/{tl_id}", response_model=TimelineRead)
def update_timeline(tl_id: int, data: TimelineUpdate, db: Session = Depends(get_db)):
    item = timeline_service.update_timeline(db, tl_id, data)
    if item is None:
        raise HTTPException(status_code=404, detail="Timeline not found.")
    return item


@router.delete("/timelines/{tl_id}", status_code=204)
def delete_timeline(tl_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_timeline(db, tl_id):
        raise HTTPException(status_code=404, detail="Timeline not found.")


@router.post("/timelines/{tl_id}/branch", response_model=TimelineRead, status_code=201)
def branch_timeline(tl_id: int, req: BranchTimelineRequest, db: Session = Depends(get_db)):
    try:
        return timeline_service.branch_timeline(db, tl_id, req.name, req.origin_event_id, req.origin_note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/timelines/{tl_id}/events", status_code=201)
def assign_event(tl_id: int, req: AssignTimelineEventRequest, db: Session = Depends(get_db)):
    try:
        timeline_service.assign_event_to_timeline(db, tl_id, req.event_id, req.display_note)
        return {"ok": True}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/timelines/{tl_id}/events/{event_id}", status_code=204)
def unassign_event(tl_id: int, event_id: int, db: Session = Depends(get_db)):
    if not timeline_service.remove_event_from_timeline(db, tl_id, event_id):
        raise HTTPException(status_code=404, detail="Timeline-event link not found.")


# ==================== EVENTS ====================


@router.get("/events")
def list_events(
    search: str = Query(default=""),
    universe_id: int | None = Query(default=None),
    timeline_id: int | None = Query(default=None),
    character_id: int | None = Query(default=None),
    location_id: int | None = Query(default=None),
    category: str = Query(default=""),
    canon_status: str = Query(default=""),
    precision: str = Query(default=""),
    sort: str = Query(default="chrono_asc"),
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return timeline_service.list_events(
        db, search=search, universe_id=universe_id, timeline_id=timeline_id,
        character_id=character_id, location_id=location_id, category=category,
        canon_status=canon_status, precision=precision, sort=sort, limit=limit, offset=offset,
    )


@router.post("/events", response_model=EventDetailRead, status_code=201)
def create_event(data: EventCreate, db: Session = Depends(get_db)):
    return timeline_service.create_event(db, data)


@router.get("/events/{event_id}", response_model=EventDetailRead)
def get_event(event_id: int, db: Session = Depends(get_db)):
    ev = timeline_service.get_event_detail(db, event_id)
    if ev is None:
        raise HTTPException(status_code=404, detail="Event not found.")
    return ev


@router.patch("/events/{event_id}", response_model=EventDetailRead)
def update_event(event_id: int, data: EventUpdate, db: Session = Depends(get_db)):
    ev = timeline_service.update_event(db, event_id, data)
    if ev is None:
        raise HTTPException(status_code=404, detail="Event not found.")
    return ev


@router.delete("/events/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_event(db, event_id):
        raise HTTPException(status_code=404, detail="Event not found.")


@router.post("/events/{event_id}/timestamps", response_model=EventTimestampRead, status_code=201)
def add_timestamp(event_id: int, data: EventTimestampCreate, db: Session = Depends(get_db)):
    try:
        return timeline_service.add_event_timestamp(db, event_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/event-timestamps/{ts_id}", status_code=204)
def delete_timestamp(ts_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_event_timestamp(db, ts_id):
        raise HTTPException(status_code=404, detail="Timestamp not found.")


@router.post("/events/{event_id}/participants", response_model=EventParticipantRead, status_code=201)
def add_participant(event_id: int, data: EventParticipantCreate, db: Session = Depends(get_db)):
    try:
        return timeline_service.add_event_participant(db, event_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/event-participants/{part_id}", status_code=204)
def delete_participant(part_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_event_participant(db, part_id):
        raise HTTPException(status_code=404, detail="Participant link not found.")


@router.post("/event-relationships", response_model=EventRelationshipRead, status_code=201)
def add_event_rel(data: EventRelationshipCreate, db: Session = Depends(get_db)):
    try:
        return timeline_service.add_event_relationship(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/event-relationships/{rel_id}", status_code=204)
def delete_event_rel(rel_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_event_relationship(db, rel_id):
        raise HTTPException(status_code=404, detail="Event relationship not found.")


@router.post("/events/{event_id}/sources", response_model=ChronologySourceRead, status_code=201)
def add_source(event_id: int, data: ChronologySourceCreate, db: Session = Depends(get_db)):
    try:
        return timeline_service.add_chronology_source(db, event_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/chronology-sources/{source_id}", status_code=204)
def delete_source(source_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_chronology_source(db, source_id):
        raise HTTPException(status_code=404, detail="Chronology source not found.")


# ==================== CHARACTER EXPERIENCED TIME & KNOWLEDGE ====================


@router.get("/characters/{character_id}/timeline", response_model=CharacterTimelineSummary)
def get_char_timeline(character_id: int, db: Session = Depends(get_db)):
    res = timeline_service.get_character_timeline_summary(db, character_id)
    if res is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return res


@router.put("/characters/{character_id}/experienced-time", response_model=ExperiencedTimeRead)
def upsert_experienced_time(character_id: int, data: ExperiencedTimeUpsert, db: Session = Depends(get_db)):
    try:
        return timeline_service.upsert_character_experienced_time(db, character_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/knowledge-records", response_model=list[KnowledgeRecordRead])
def list_knowledge(
    character_id: int | None = Query(default=None),
    event_id: int | None = Query(default=None),
    search: str = Query(default=""),
    db: Session = Depends(get_db),
):
    return timeline_service.list_knowledge_records(db, character_id=character_id, event_id=event_id, search=search)


@router.post("/knowledge-records", response_model=KnowledgeRecordRead, status_code=201)
def create_knowledge(data: KnowledgeRecordCreate, db: Session = Depends(get_db)):
    try:
        return timeline_service.create_knowledge_record(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/knowledge-records/{rec_id}", status_code=204)
def delete_knowledge(rec_id: int, db: Session = Depends(get_db)):
    if not timeline_service.delete_knowledge_record(db, rec_id):
        raise HTTPException(status_code=404, detail="Knowledge record not found.")


# ==================== CONTINUITY & CHRONOLOGY WARNINGS ====================


@router.get("/temporal-warnings", response_model=list[ChronologyWarning])
def list_warnings(db: Session = Depends(get_db)):
    return timeline_service.get_temporal_warnings(db)
