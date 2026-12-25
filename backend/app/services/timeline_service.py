"""Service layer for Storyverse V0.7: Timeline & Temporal Canon.

Core guarantees:
- Zero Earth-time hardcoding; incomplete fictional calendars are fully supported.
- Bidirectional time conversion calculator preserves both local and external clocks
  and flags variable/stasis/reversed/ambiguous rules instead of silently guessing.
- Disputed/conflicting event timestamps and sources are preserved side by side.
- Deterministic continuity warnings detect circular ordering, conflicting dates,
  missing clocks, ambiguous conversions, and potential knowledge anomalies without
  ever rewriting the author's canon.
- An event occurring NEVER auto-creates a character knowledge record.
"""

from __future__ import annotations

import json
from collections import deque
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.character import Character
from app.models.lore import LoreEntry
from app.models.project import Project
from app.models.relationship import Bloodline
from app.models.timeline import (
    CharacterExperiencedTime,
    CharacterKnowledgeRecord,
    ChronologySource,
    Event,
    EventParticipant,
    EventRelationship,
    EventTimestamp,
    TimeConversion,
    Timeline,
    TimelineEvent,
    TimeSystem,
    TimeUnit,
)
from app.models.universe import Universe
from app.models.world import Civilization, Location, Species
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
    EventSummaryRead,
    EventTimestampCreate,
    EventTimestampRead,
    EventUpdate,
    ExperiencedTimeRead,
    ExperiencedTimeUpsert,
    KnowledgeRecordCreate,
    KnowledgeRecordRead,
    MonthDef,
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
from app.utils.time_utils import utc_now


# ==================== TIME SYSTEMS & UNITS ====================


def _ts_to_read(db: Session, ts: TimeSystem) -> TimeSystemRead:
    uni = db.get(Universe, ts.universe_id) if ts.universe_id else None
    par = db.get(TimeSystem, ts.parent_time_system_id) if ts.parent_time_system_id else None
    units = [
        TimeUnitRead(
            id=u.id, time_system_id=u.time_system_id, name=u.name, plural_name=u.plural_name,
            symbol=u.symbol, order_index=u.order_index, units_per_parent=u.units_per_parent,
            parent_unit_name=u.parent_unit_name, notes=u.notes,
        )
        for u in db.scalars(
            select(TimeUnit).where(TimeUnit.time_system_id == ts.id).order_by(TimeUnit.order_index.asc(), TimeUnit.id.asc())
        ).all()
    ]
    raw_months = json.loads(ts.months_json or "[]")
    months = [MonthDef(**m) for m in raw_months if isinstance(m, dict) and m.get("name")]
    return TimeSystemRead(
        id=ts.id, universe_id=ts.universe_id, universe_name=uni.name if uni else None,
        parent_time_system_id=ts.parent_time_system_id,
        parent_time_system_name=par.name if par else None,
        scope_entity_type=ts.scope_entity_type, scope_entity_id=ts.scope_entity_id,
        name=ts.name, description=ts.description, calendar_name=ts.calendar_name,
        calendar_type=ts.calendar_type, is_complete=ts.is_complete,
        year_length_note=ts.year_length_note, day_length_note=ts.day_length_note,
        months=months, epoch_reference=ts.epoch_reference,
        date_format_pattern=ts.date_format_pattern, canon_status=ts.canon_status,
        notes=ts.notes, units=units, created_at=ts.created_at, updated_at=ts.updated_at,
    )


def list_time_systems(db: Session, universe_id: int | None = None) -> list[TimeSystemRead]:
    stmt = select(TimeSystem)
    if universe_id is not None:
        stmt = stmt.where(TimeSystem.universe_id == universe_id)
    stmt = stmt.order_by(TimeSystem.name.asc())
    return [_ts_to_read(db, ts) for ts in db.scalars(stmt).all()]


def create_time_system(db: Session, data: TimeSystemCreate) -> TimeSystemRead:
    now = utc_now()
    ts = TimeSystem(
        universe_id=data.universe_id, parent_time_system_id=data.parent_time_system_id,
        scope_entity_type=data.scope_entity_type, scope_entity_id=data.scope_entity_id,
        name=data.name.strip(), description=data.description.strip(),
        calendar_name=data.calendar_name.strip(), calendar_type=data.calendar_type,
        is_complete=data.is_complete, year_length_note=data.year_length_note.strip(),
        day_length_note=data.day_length_note.strip(),
        months_json=json.dumps([m.model_dump() for m in data.months], ensure_ascii=False),
        epoch_reference=data.epoch_reference.strip(),
        date_format_pattern=data.date_format_pattern.strip(),
        canon_status=data.canon_status, notes=data.notes.strip(),
        created_at=now, updated_at=now,
    )
    db.add(ts)
    db.commit()
    db.refresh(ts)
    return _ts_to_read(db, ts)


def update_time_system(db: Session, ts_id: int, data: TimeSystemUpdate) -> TimeSystemRead | None:
    ts = db.get(TimeSystem, ts_id)
    if ts is None:
        return None
    updates = data.model_dump(exclude_unset=True)
    if "months" in updates and updates["months"] is not None:
        ts.months_json = json.dumps(updates.pop("months"), ensure_ascii=False)
    for k, v in updates.items():
        if isinstance(v, str):
            v = v.strip()
        setattr(ts, k, v)
    ts.updated_at = utc_now()
    db.commit()
    db.refresh(ts)
    return _ts_to_read(db, ts)


def delete_time_system(db: Session, ts_id: int) -> bool:
    ts = db.get(TimeSystem, ts_id)
    if ts is None:
        return False
    db.delete(ts)
    db.commit()
    return True


def add_time_unit(db: Session, ts_id: int, data: TimeUnitCreate) -> TimeUnitRead:
    ts = db.get(TimeSystem, ts_id)
    if ts is None:
        raise ValueError("Time system not found.")
    u = TimeUnit(
        time_system_id=ts_id, name=data.name.strip(), plural_name=data.plural_name.strip(),
        symbol=data.symbol.strip(), order_index=data.order_index,
        units_per_parent=data.units_per_parent, parent_unit_name=data.parent_unit_name.strip(),
        notes=data.notes.strip(), created_at=utc_now(),
    )
    db.add(u)
    db.commit()
    db.refresh(u)
    return TimeUnitRead(
        id=u.id, time_system_id=u.time_system_id, name=u.name, plural_name=u.plural_name,
        symbol=u.symbol, order_index=u.order_index, units_per_parent=u.units_per_parent,
        parent_unit_name=u.parent_unit_name, notes=u.notes,
    )


def delete_time_unit(db: Session, unit_id: int) -> bool:
    u = db.get(TimeUnit, unit_id)
    if u is None:
        return False
    db.delete(u)
    db.commit()
    return True


# ==================== TIME CONVERSIONS ====================


def _conv_to_read(db: Session, c: TimeConversion) -> TimeConversionRead:
    s = db.get(TimeSystem, c.source_time_system_id)
    t = db.get(TimeSystem, c.target_time_system_id)
    loc = db.get(Location, c.location_id) if c.location_id else None
    return TimeConversionRead(
        id=c.id, source_time_system_id=c.source_time_system_id,
        target_time_system_id=c.target_time_system_id,
        source_time_system_name=s.name if s else "(Deleted)",
        target_time_system_name=t.name if t else "(Deleted)",
        source_quantity=c.source_quantity, source_unit=c.source_unit,
        target_quantity=c.target_quantity, target_unit=c.target_unit,
        direction_mode=c.direction_mode, conversion_type=c.conversion_type,
        temporal_condition=c.temporal_condition, location_id=c.location_id,
        location_name=loc.name if loc else None, validity_period=c.validity_period,
        condition_rules=c.condition_rules, exceptions=c.exceptions,
        is_ambiguous=c.is_ambiguous, canon_status=c.canon_status, notes=c.notes,
        created_at=c.created_at, updated_at=c.updated_at,
    )


def list_conversions(db: Session) -> list[TimeConversionRead]:
    return [_conv_to_read(db, c) for c in db.scalars(select(TimeConversion).order_by(TimeConversion.id.desc())).all()]


def create_conversion(db: Session, data: TimeConversionCreate) -> TimeConversionRead:
    if db.get(TimeSystem, data.source_time_system_id) is None or db.get(TimeSystem, data.target_time_system_id) is None:
        raise ValueError("Both source and target time systems must exist.")
    now = utc_now()
    c = TimeConversion(
        source_time_system_id=data.source_time_system_id,
        target_time_system_id=data.target_time_system_id,
        source_quantity=data.source_quantity, source_unit=data.source_unit.strip(),
        target_quantity=data.target_quantity, target_unit=data.target_unit.strip(),
        direction_mode=data.direction_mode, conversion_type=data.conversion_type,
        temporal_condition=data.temporal_condition, location_id=data.location_id,
        validity_period=data.validity_period.strip(),
        condition_rules=data.condition_rules.strip(), exceptions=data.exceptions.strip(),
        is_ambiguous=data.is_ambiguous, canon_status=data.canon_status, notes=data.notes.strip(),
        created_at=now, updated_at=now,
    )
    db.add(c)
    db.commit()
    db.refresh(c)
    return _conv_to_read(db, c)


def delete_conversion(db: Session, conv_id: int) -> bool:
    c = db.get(TimeConversion, conv_id)
    if c is None:
        return False
    db.delete(c)
    db.commit()
    return True


def calculate_conversion(db: Session, req: TimeConvertCalcRequest) -> TimeConvertCalcResponse:
    c = db.get(TimeConversion, req.conversion_id)
    if c is None:
        raise ValueError("Time conversion rule not found.")
    src = db.get(TimeSystem, c.source_time_system_id)
    tgt = db.get(TimeSystem, c.target_time_system_id)
    src_name = src.name if src else "Source Clock"
    tgt_name = tgt.name if tgt else "Target Clock"

    warnings: list[str] = []
    if c.is_ambiguous:
        warnings.append("This conversion is flagged as ambiguous or disputed by the author.")
    if c.conversion_type != "constant":
        warnings.append(f"Conversion type is '{c.conversion_type}'; result shows baseline ratio only — verify condition rules: {c.condition_rules or 'none specified'}.")
    if c.exceptions:
        warnings.append(f"Exceptions apply: {c.exceptions}")

    if c.temporal_condition == "Temporal Stasis":
        warnings.append("Temporal Stasis active: elapsed time does not progress linearly; no numeric calculation applied.")
        return TimeConvertCalcResponse(
            conversion_id=c.id, direction=req.direction,
            input_clock_name=src_name if req.direction == "forward" else tgt_name,
            input_value=req.input_value,
            input_unit=c.source_unit if req.direction == "forward" else c.target_unit,
            output_clock_name=tgt_name if req.direction == "forward" else src_name,
            output_value=None,
            output_unit=c.target_unit if req.direction == "forward" else c.source_unit,
            temporal_condition=c.temporal_condition, conversion_type=c.conversion_type,
            is_exact=False, warnings=warnings,
        )

    sign = -1.0 if (c.temporal_condition == "Reversed Time Flow" or c.direction_mode == "reversed") else 1.0
    if sign < 0:
        warnings.append("Reversed time flow: output sign is inverted to indicate opposing direction.")

    if req.direction == "reverse":
        if c.direction_mode == "source_to_target":
            warnings.append("Rule is marked source-to-target only; reverse calculation is advisory.")
        ratio = c.source_quantity / c.target_quantity
        out_val = round(req.input_value * ratio * sign, 6)
        return TimeConvertCalcResponse(
            conversion_id=c.id, direction="reverse",
            input_clock_name=tgt_name, input_value=req.input_value, input_unit=c.target_unit,
            output_clock_name=src_name, output_value=out_val, output_unit=c.source_unit,
            temporal_condition=c.temporal_condition, conversion_type=c.conversion_type,
            is_exact=(c.conversion_type == "constant" and not c.is_ambiguous), warnings=warnings,
        )

    ratio = c.target_quantity / c.source_quantity
    out_val = round(req.input_value * ratio * sign, 6)
    return TimeConvertCalcResponse(
        conversion_id=c.id, direction="forward",
        input_clock_name=src_name, input_value=req.input_value, input_unit=c.source_unit,
        output_clock_name=tgt_name, output_value=out_val, output_unit=c.target_unit,
        temporal_condition=c.temporal_condition, conversion_type=c.conversion_type,
        is_exact=(c.conversion_type == "constant" and not c.is_ambiguous), warnings=warnings,
    )


# ==================== TIMELINES ====================


def _tl_to_read(db: Session, tl: Timeline) -> TimelineRead:
    uni = db.get(Universe, tl.universe_id) if tl.universe_id else None
    par = db.get(Timeline, tl.parent_timeline_id) if tl.parent_timeline_id else None
    ts = db.get(TimeSystem, tl.primary_time_system_id) if tl.primary_time_system_id else None
    ecnt = int(db.scalar(select(func.count(TimelineEvent.id)).where(TimelineEvent.timeline_id == tl.id)) or 0)
    return TimelineRead(
        id=tl.id, universe_id=tl.universe_id, universe_name=uni.name if uni else None,
        parent_timeline_id=tl.parent_timeline_id, parent_timeline_name=par.name if par else None,
        primary_time_system_id=tl.primary_time_system_id,
        primary_time_system_name=ts.name if ts else None,
        branch_origin_event_id=tl.branch_origin_event_id,
        name=tl.name, timeline_type=tl.timeline_type, description=tl.description,
        status=tl.status, branch_origin_note=tl.branch_origin_note,
        canon_status=tl.canon_status, tags=tl.tags, notes=tl.notes,
        event_count=ecnt, created_at=tl.created_at, updated_at=tl.updated_at,
    )


def list_timelines(db: Session, universe_id: int | None = None) -> list[TimelineRead]:
    stmt = select(Timeline)
    if universe_id is not None:
        stmt = stmt.where(Timeline.universe_id == universe_id)
    stmt = stmt.order_by(Timeline.updated_at.desc(), Timeline.id.desc())
    return [_tl_to_read(db, tl) for tl in db.scalars(stmt).all()]


def create_timeline(db: Session, data: TimelineCreate) -> TimelineRead:
    now = utc_now()
    tl = Timeline(
        universe_id=data.universe_id, parent_timeline_id=data.parent_timeline_id,
        primary_time_system_id=data.primary_time_system_id,
        branch_origin_event_id=data.branch_origin_event_id,
        name=data.name.strip(), timeline_type=data.timeline_type,
        description=data.description.strip(), status=data.status,
        branch_origin_note=data.branch_origin_note.strip(),
        canon_status=data.canon_status, tags=data.tags.strip(), notes=data.notes.strip(),
        created_at=now, updated_at=now,
    )
    db.add(tl)
    db.commit()
    db.refresh(tl)
    return _tl_to_read(db, tl)


def update_timeline(db: Session, tl_id: int, data: TimelineUpdate) -> TimelineRead | None:
    tl = db.get(Timeline, tl_id)
    if tl is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if isinstance(v, str):
            v = v.strip()
        setattr(tl, k, v)
    tl.updated_at = utc_now()
    db.commit()
    db.refresh(tl)
    return _tl_to_read(db, tl)


def delete_timeline(db: Session, tl_id: int) -> bool:
    tl = db.get(Timeline, tl_id)
    if tl is None:
        return False
    db.delete(tl)
    db.commit()
    return True


def branch_timeline(db: Session, source_tl_id: int, new_name: str, origin_event_id: int | None = None, origin_note: str = "") -> TimelineRead:
    src = db.get(Timeline, source_tl_id)
    if src is None:
        raise ValueError("Source timeline not found.")
    now = utc_now()
    branch = Timeline(
        universe_id=src.universe_id,
        parent_timeline_id=src.id,
        primary_time_system_id=src.primary_time_system_id,
        branch_origin_event_id=origin_event_id,
        name=new_name.strip(),
        timeline_type="Branching",
        description=f"Branched from '{src.name}'.",
        status="Hypothetical",
        branch_origin_note=origin_note.strip(),
        canon_status="Provisional Canon",
        created_at=now, updated_at=now,
    )
    db.add(branch)
    db.flush()
    # Optionally copy origin event link only — never merges alternate timelines automatically
    if origin_event_id and db.get(Event, origin_event_id):
        db.add(TimelineEvent(timeline_id=branch.id, event_id=origin_event_id, display_note="Branch origin", created_at=now))
    db.commit()
    db.refresh(branch)
    return _tl_to_read(db, branch)


def compare_timelines(db: Session, tl_a_id: int, tl_b_id: int) -> TimelineCompareResponse:
    tla = db.get(Timeline, tl_a_id)
    tlb = db.get(Timeline, tl_b_id)
    if tla is None or tlb is None:
        raise ValueError("Both timelines must exist to compare.")
    a_ids = set(db.scalars(select(TimelineEvent.event_id).where(TimelineEvent.timeline_id == tl_a_id)).all())
    b_ids = set(db.scalars(select(TimelineEvent.event_id).where(TimelineEvent.timeline_id == tl_b_id)).all())

    def _evs(id_set: set[int]) -> list[EventSummaryRead]:
        if not id_set:
            return []
        rows = db.scalars(select(Event).where(Event.id.in_(id_set)).order_by(Event.sort_order_num.asc().nulls_last(), Event.id.asc())).all()
        return [_event_summary(db, ev) for ev in rows]

    return TimelineCompareResponse(
        timeline_a=_tl_to_read(db, tla),
        timeline_b=_tl_to_read(db, tlb),
        shared_events=_evs(a_ids & b_ids),
        only_in_a=_evs(a_ids - b_ids),
        only_in_b=_evs(b_ids - a_ids),
    )


# ==================== EVENTS ====================


def _resolve_entity_label(db: Session, entity_type: str, entity_id: int) -> str:
    et = entity_type.strip().lower()
    model_map: dict[str, tuple[Any, str]] = {
        "character": (Character, "full_name"),
        "location": (Location, "name"),
        "dimension": (Location, "name"),
        "civilization": (Civilization, "name"),
        "species": (Species, "name"),
        "faction": (LoreEntry, "name"),
        "lore": (LoreEntry, "name"),
        "technology": (LoreEntry, "name"),
        "artifact": (LoreEntry, "name"),
        "bloodline": (Bloodline, "name"),
        "event": (Event, "name"),
    }
    entry = model_map.get(et)
    if not entry:
        return f"{entity_type} #{entity_id}"
    obj = db.get(entry[0], entity_id)
    return str(getattr(obj, entry[1])) if obj else f"(Deleted {entity_type} #{entity_id})"


def _event_summary(db: Session, ev: Event) -> EventSummaryRead:
    uni = db.get(Universe, ev.universe_id) if ev.universe_id else None
    proj = db.get(Project, ev.project_id) if ev.project_id else None
    ts = db.get(TimeSystem, ev.primary_time_system_id) if ev.primary_time_system_id else None
    tl_ids = list(db.scalars(select(TimelineEvent.timeline_id).where(TimelineEvent.event_id == ev.id)).all())
    tl_names = [db.get(Timeline, tid).name for tid in tl_ids if db.get(Timeline, tid)]  # type: ignore[union-attr]
    p_cnt = int(db.scalar(select(func.count(EventParticipant.id)).where(EventParticipant.event_id == ev.id)) or 0)
    t_cnt = int(db.scalar(select(func.count(EventTimestamp.id)).where(EventTimestamp.event_id == ev.id)) or 0)
    d_cnt = int(db.scalar(select(func.count(EventTimestamp.id)).where(EventTimestamp.event_id == ev.id, EventTimestamp.is_disputed.is_(True))) or 0)
    s_cnt = int(db.scalar(select(func.count(ChronologySource.id)).where(ChronologySource.event_id == ev.id)) or 0)
    return EventSummaryRead(
        id=ev.id, universe_id=ev.universe_id, universe_name=uni.name if uni else None,
        series_id=ev.series_id, project_id=ev.project_id, project_title=proj.title if proj else None,
        part_id=ev.part_id, primary_time_system_id=ev.primary_time_system_id,
        primary_time_system_name=ts.name if ts else None,
        name=ev.name, description=ev.description, category=ev.category, importance=ev.importance,
        status=ev.status, canon_status=ev.canon_status, duration_type=ev.duration_type,
        duration_note=ev.duration_note, repetition_rule=ev.repetition_rule,
        date_precision=ev.date_precision, primary_date_label=ev.primary_date_label,
        sort_order_num=ev.sort_order_num, confidence_level=ev.confidence_level,
        is_temporal_anomaly=ev.is_temporal_anomaly, tags=ev.tags,
        timeline_ids=tl_ids, timeline_names=tl_names,
        participant_count=p_cnt, timestamp_count=t_cnt, disputed_timestamp_count=d_cnt,
        source_count=s_cnt, created_at=ev.created_at, updated_at=ev.updated_at,
    )


def list_events(
    db: Session,
    search: str = "",
    universe_id: int | None = None,
    timeline_id: int | None = None,
    character_id: int | None = None,
    location_id: int | None = None,
    category: str = "",
    canon_status: str = "",
    precision: str = "",
    sort: str = "chrono_asc",
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    stmt = select(Event)
    if universe_id is not None:
        stmt = stmt.where(Event.universe_id == universe_id)
    if timeline_id is not None:
        ev_ids = select(TimelineEvent.event_id).where(TimelineEvent.timeline_id == timeline_id)
        stmt = stmt.where(Event.id.in_(ev_ids))
    if character_id is not None:
        ev_ids = select(EventParticipant.event_id).where(
            func.lower(EventParticipant.entity_type) == "character",
            EventParticipant.entity_id == character_id,
        )
        stmt = stmt.where(Event.id.in_(ev_ids))
    if location_id is not None:
        ev_ids = select(EventParticipant.event_id).where(
            func.lower(EventParticipant.entity_type).in_(["location", "dimension"]),
            EventParticipant.entity_id == location_id,
        )
        stmt = stmt.where(Event.id.in_(ev_ids))
    if category:
        stmt = stmt.where(func.lower(Event.category) == category.strip().lower())
    if canon_status:
        stmt = stmt.where(Event.canon_status == canon_status)
    if precision:
        stmt = stmt.where(Event.date_precision == precision)
    if search.strip():
        q = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(Event.name.ilike(q), Event.description.ilike(q), Event.primary_date_label.ilike(q), Event.tags.ilike(q))
        )

    if sort == "updated_desc":
        stmt = stmt.order_by(Event.updated_at.desc(), Event.id.desc())
    elif sort == "name_asc":
        stmt = stmt.order_by(Event.name.asc())
    else:
        stmt = stmt.order_by(Event.sort_order_num.asc().nulls_last(), Event.id.asc())

    rows = list(db.scalars(stmt).all())
    total = len(rows)
    sliced = rows[offset : offset + limit]
    return {"total": total, "items": [_event_summary(db, ev) for ev in sliced]}


def get_event_detail(db: Session, event_id: int) -> EventDetailRead | None:
    ev = db.get(Event, event_id)
    if ev is None:
        return None
    summary = _event_summary(db, ev)
    timestamps = []
    for t in db.scalars(select(EventTimestamp).where(EventTimestamp.event_id == ev.id).order_by(EventTimestamp.is_primary_display.desc(), EventTimestamp.id.asc())).all():
        ts_obj = db.get(TimeSystem, t.time_system_id) if t.time_system_id else None
        ch_obj = db.get(Character, t.character_id) if t.character_id else None
        loc_obj = db.get(Location, t.location_id) if t.location_id else None
        timestamps.append(EventTimestampRead(
            id=t.id, event_id=t.event_id, time_system_id=t.time_system_id,
            time_system_name=ts_obj.name if ts_obj else None, clock_role=t.clock_role,
            character_id=t.character_id, character_name=ch_obj.full_name if ch_obj else None,
            location_id=t.location_id, location_name=loc_obj.name if loc_obj else None,
            date_label=t.date_label, end_date_label=t.end_date_label, elapsed_label=t.elapsed_label,
            precision=t.precision, source_label=t.source_label, is_disputed=t.is_disputed,
            is_primary_display=t.is_primary_display, notes=t.notes, created_at=t.created_at,
        ))
    participants = [
        EventParticipantRead(
            id=p.id, event_id=p.event_id, entity_type=p.entity_type, entity_id=p.entity_id,
            entity_label=_resolve_entity_label(db, p.entity_type, p.entity_id),
            role=p.role, custom_role_note=p.custom_role_note, notes=p.notes, created_at=p.created_at,
        )
        for p in db.scalars(select(EventParticipant).where(EventParticipant.event_id == ev.id)).all()
    ]
    outgoing = [
        EventRelationshipRead(
            id=r.id, source_event_id=r.source_event_id, target_event_id=r.target_event_id,
            source_event_name=ev.name,
            target_event_name=(db.get(Event, r.target_event_id).name if db.get(Event, r.target_event_id) else "(Deleted)"),  # type: ignore[union-attr]
            relation_type=r.relation_type, canon_status=r.canon_status, notes=r.notes, created_at=r.created_at,
        )
        for r in db.scalars(select(EventRelationship).where(EventRelationship.source_event_id == ev.id)).all()
    ]
    incoming = [
        EventRelationshipRead(
            id=r.id, source_event_id=r.source_event_id, target_event_id=r.target_event_id,
            source_event_name=(db.get(Event, r.source_event_id).name if db.get(Event, r.source_event_id) else "(Deleted)"),  # type: ignore[union-attr]
            target_event_name=ev.name,
            relation_type=r.relation_type, canon_status=r.canon_status, notes=r.notes, created_at=r.created_at,
        )
        for r in db.scalars(select(EventRelationship).where(EventRelationship.target_event_id == ev.id)).all()
    ]
    sources = [
        ChronologySourceRead(
            id=s.id, event_id=s.event_id, source_type=s.source_type, source_record_id=s.source_record_id,
            source_label=s.source_label, proposed_date_label=s.proposed_date_label,
            reliability_note=s.reliability_note, canon_status=s.canon_status,
            excerpt_notes=s.excerpt_notes, created_at=s.created_at,
        )
        for s in db.scalars(select(ChronologySource).where(ChronologySource.event_id == ev.id)).all()
    ]
    k_cnt = int(db.scalar(select(func.count(CharacterKnowledgeRecord.id)).where(CharacterKnowledgeRecord.event_id == ev.id)) or 0)
    return EventDetailRead(
        **summary.model_dump(),
        earliest_date_label=ev.earliest_date_label, latest_date_label=ev.latest_date_label,
        estimated_date_label=ev.estimated_date_label, uncertainty_notes=ev.uncertainty_notes,
        notes=ev.notes, timestamps=timestamps, participants=participants,
        outgoing_relations=outgoing, incoming_relations=incoming, sources=sources,
        knowledge_records_count=k_cnt,
    )


def create_event(db: Session, data: EventCreate) -> EventDetailRead:
    now = utc_now()
    ev = Event(
        universe_id=data.universe_id, series_id=data.series_id, project_id=data.project_id,
        part_id=data.part_id, primary_time_system_id=data.primary_time_system_id,
        name=data.name.strip(), description=data.description.strip(), category=data.category,
        importance=data.importance, status=data.status, canon_status=data.canon_status,
        duration_type=data.duration_type, duration_note=data.duration_note.strip(),
        repetition_rule=data.repetition_rule.strip(), date_precision=data.date_precision,
        primary_date_label=data.primary_date_label.strip(), sort_order_num=data.sort_order_num,
        earliest_date_label=data.earliest_date_label.strip(), latest_date_label=data.latest_date_label.strip(),
        estimated_date_label=data.estimated_date_label.strip(), confidence_level=data.confidence_level,
        uncertainty_notes=data.uncertainty_notes.strip(), is_temporal_anomaly=data.is_temporal_anomaly,
        tags=data.tags.strip(), notes=data.notes.strip(), created_at=now, updated_at=now,
    )
    db.add(ev)
    db.flush()
    for tid in data.timeline_ids:
        if db.get(Timeline, tid):
            db.add(TimelineEvent(timeline_id=tid, event_id=ev.id, created_at=now))
    db.commit()
    return get_event_detail(db, ev.id)  # type: ignore[return-value]


def update_event(db: Session, event_id: int, data: EventUpdate) -> EventDetailRead | None:
    ev = db.get(Event, event_id)
    if ev is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if isinstance(v, str):
            v = v.strip()
        setattr(ev, k, v)
    ev.updated_at = utc_now()
    db.commit()
    return get_event_detail(db, ev.id)


def delete_event(db: Session, event_id: int) -> bool:
    ev = db.get(Event, event_id)
    if ev is None:
        return False
    db.delete(ev)
    db.commit()
    return True


def assign_event_to_timeline(db: Session, timeline_id: int, event_id: int, display_note: str = "") -> None:
    if db.get(Timeline, timeline_id) is None or db.get(Event, event_id) is None:
        raise ValueError("Timeline and event must exist.")
    existing = db.scalar(select(TimelineEvent).where(TimelineEvent.timeline_id == timeline_id, TimelineEvent.event_id == event_id))
    if not existing:
        db.add(TimelineEvent(timeline_id=timeline_id, event_id=event_id, display_note=display_note.strip(), created_at=utc_now()))
        db.commit()


def remove_event_from_timeline(db: Session, timeline_id: int, event_id: int) -> bool:
    row = db.scalar(select(TimelineEvent).where(TimelineEvent.timeline_id == timeline_id, TimelineEvent.event_id == event_id))
    if row is None:
        return False
    db.delete(row)
    db.commit()
    return True


def add_event_timestamp(db: Session, event_id: int, data: EventTimestampCreate) -> EventTimestampRead:
    if db.get(Event, event_id) is None:
        raise ValueError("Event not found.")
    t = EventTimestamp(
        event_id=event_id, time_system_id=data.time_system_id, clock_role=data.clock_role,
        character_id=data.character_id, location_id=data.location_id,
        date_label=data.date_label.strip(), end_date_label=data.end_date_label.strip(),
        elapsed_label=data.elapsed_label.strip(), precision=data.precision,
        source_label=data.source_label.strip(), is_disputed=data.is_disputed,
        is_primary_display=data.is_primary_display, notes=data.notes.strip(), created_at=utc_now(),
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    ts_obj = db.get(TimeSystem, t.time_system_id) if t.time_system_id else None
    ch_obj = db.get(Character, t.character_id) if t.character_id else None
    loc_obj = db.get(Location, t.location_id) if t.location_id else None
    return EventTimestampRead(
        id=t.id, event_id=t.event_id, time_system_id=t.time_system_id,
        time_system_name=ts_obj.name if ts_obj else None, clock_role=t.clock_role,
        character_id=t.character_id, character_name=ch_obj.full_name if ch_obj else None,
        location_id=t.location_id, location_name=loc_obj.name if loc_obj else None,
        date_label=t.date_label, end_date_label=t.end_date_label, elapsed_label=t.elapsed_label,
        precision=t.precision, source_label=t.source_label, is_disputed=t.is_disputed,
        is_primary_display=t.is_primary_display, notes=t.notes, created_at=t.created_at,
    )


def delete_event_timestamp(db: Session, ts_id: int) -> bool:
    t = db.get(EventTimestamp, ts_id)
    if t is None:
        return False
    db.delete(t)
    db.commit()
    return True


def add_event_participant(db: Session, event_id: int, data: EventParticipantCreate) -> EventParticipantRead:
    if db.get(Event, event_id) is None:
        raise ValueError("Event not found.")
    dup = db.scalar(select(EventParticipant).where(
        EventParticipant.event_id == event_id,
        func.lower(EventParticipant.entity_type) == data.entity_type.strip().lower(),
        EventParticipant.entity_id == data.entity_id,
        func.lower(EventParticipant.role) == data.role.strip().lower(),
    ))
    if dup:
        raise ValueError("Participant link with that role already exists.")
    p = EventParticipant(
        event_id=event_id, entity_type=data.entity_type.strip().lower(), entity_id=data.entity_id,
        role=data.role.strip() or "Participant", custom_role_note=data.custom_role_note.strip(),
        notes=data.notes.strip(), created_at=utc_now(),
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    return EventParticipantRead(
        id=p.id, event_id=p.event_id, entity_type=p.entity_type, entity_id=p.entity_id,
        entity_label=_resolve_entity_label(db, p.entity_type, p.entity_id),
        role=p.role, custom_role_note=p.custom_role_note, notes=p.notes, created_at=p.created_at,
    )


def delete_event_participant(db: Session, part_id: int) -> bool:
    p = db.get(EventParticipant, part_id)
    if p is None:
        return False
    db.delete(p)
    db.commit()
    return True


def add_event_relationship(db: Session, data: EventRelationshipCreate) -> EventRelationshipRead:
    if data.source_event_id == data.target_event_id:
        raise ValueError("An event cannot reference itself.")
    s = db.get(Event, data.source_event_id)
    t = db.get(Event, data.target_event_id)
    if s is None or t is None:
        raise ValueError("Both events must exist.")
    dup = db.scalar(select(EventRelationship).where(
        EventRelationship.source_event_id == s.id,
        EventRelationship.target_event_id == t.id,
        func.lower(EventRelationship.relation_type) == data.relation_type.strip().lower(),
    ))
    if dup:
        raise ValueError("This event relationship already exists.")
    # Save intentionally without silently rearranging — circular ordering is surfaced in Continuity Warnings!
    r = EventRelationship(
        source_event_id=s.id, target_event_id=t.id, relation_type=data.relation_type.strip(),
        canon_status=data.canon_status, notes=data.notes.strip(), created_at=utc_now(),
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return EventRelationshipRead(
        id=r.id, source_event_id=r.source_event_id, target_event_id=r.target_event_id,
        source_event_name=s.name, target_event_name=t.name,
        relation_type=r.relation_type, canon_status=r.canon_status, notes=r.notes, created_at=r.created_at,
    )


def delete_event_relationship(db: Session, rel_id: int) -> bool:
    r = db.get(EventRelationship, rel_id)
    if r is None:
        return False
    db.delete(r)
    db.commit()
    return True


def add_chronology_source(db: Session, event_id: int, data: ChronologySourceCreate) -> ChronologySourceRead:
    if db.get(Event, event_id) is None:
        raise ValueError("Event not found.")
    s = ChronologySource(
        event_id=event_id, source_type=data.source_type, source_record_id=data.source_record_id,
        source_label=data.source_label.strip(), proposed_date_label=data.proposed_date_label.strip(),
        reliability_note=data.reliability_note.strip(), canon_status=data.canon_status,
        excerpt_notes=data.excerpt_notes.strip(), created_at=utc_now(),
    )
    db.add(s)
    db.commit()
    db.refresh(s)
    return ChronologySourceRead(
        id=s.id, event_id=s.event_id, source_type=s.source_type, source_record_id=s.source_record_id,
        source_label=s.source_label, proposed_date_label=s.proposed_date_label,
        reliability_note=s.reliability_note, canon_status=s.canon_status,
        excerpt_notes=s.excerpt_notes, created_at=s.created_at,
    )


def delete_chronology_source(db: Session, source_id: int) -> bool:
    s = db.get(ChronologySource, source_id)
    if s is None:
        return False
    db.delete(s)
    db.commit()
    return True


# ==================== CHARACTER EXPERIENCED TIME & KNOWLEDGE ====================


def get_character_experienced_time(db: Session, char_id: int) -> ExperiencedTimeRead | None:
    ch = db.get(Character, char_id)
    if ch is None:
        return None
    rec = db.scalar(select(CharacterExperiencedTime).where(CharacterExperiencedTime.character_id == char_id))
    if rec is None:
        return ExperiencedTimeRead(character_id=ch.id, character_name=ch.full_name)
    ts = db.get(TimeSystem, rec.birth_time_system_id) if rec.birth_time_system_id else None
    return ExperiencedTimeRead(
        character_id=ch.id, character_name=ch.full_name,
        birth_date_label=rec.birth_date_label, birth_time_system_id=rec.birth_time_system_id,
        birth_time_system_name=ts.name if ts else None,
        chronological_age_label=rec.chronological_age_label,
        subjective_age_label=rec.subjective_age_label,
        current_story_age_label=rec.current_story_age_label,
        time_in_other_dimensions=rec.time_in_other_dimensions,
        time_in_stasis=rec.time_in_stasis,
        temporal_anomaly_delta=rec.temporal_anomaly_delta,
        known_absences=rec.known_absences,
        is_unknown_age=rec.is_unknown_age, is_estimated=rec.is_estimated,
        calculation_basis=rec.calculation_basis, author_override_note=rec.author_override_note,
        updated_at=rec.updated_at,
    )


def upsert_character_experienced_time(db: Session, char_id: int, data: ExperiencedTimeUpsert) -> ExperiencedTimeRead:
    if db.get(Character, char_id) is None:
        raise ValueError("Character not found.")
    rec = db.scalar(select(CharacterExperiencedTime).where(CharacterExperiencedTime.character_id == char_id))
    now = utc_now()
    if rec is None:
        rec = CharacterExperiencedTime(character_id=char_id, updated_at=now, **data.model_dump())
        db.add(rec)
    else:
        for k, v in data.model_dump().items():
            setattr(rec, k, v.strip() if isinstance(v, str) else v)
        rec.updated_at = now
    db.commit()
    return get_character_experienced_time(db, char_id)  # type: ignore[return-value]


def _knowledge_to_read(db: Session, k: CharacterKnowledgeRecord) -> KnowledgeRecordRead:
    ch = db.get(Character, k.character_id)
    ev = db.get(Event, k.event_id) if k.event_id else None
    ts = db.get(TimeSystem, k.time_system_id) if k.time_system_id else None
    inf = db.get(Character, k.informed_by_character_id) if k.informed_by_character_id else None
    return KnowledgeRecordRead(
        id=k.id, character_id=k.character_id, character_name=ch.full_name if ch else "(Deleted)",
        event_id=k.event_id, event_name=ev.name if ev else None,
        information_title=k.information_title, learned_date_label=k.learned_date_label,
        time_system_id=k.time_system_id, time_system_name=ts.name if ts else None,
        how_learned=k.how_learned, informed_by_character_id=k.informed_by_character_id,
        informed_by_character_name=inf.full_name if inf else None,
        informed_by_label=k.informed_by_label, is_accurate=k.is_accurate,
        completeness=k.completeness, character_belief=k.character_belief,
        was_later_corrected=k.was_later_corrected, correction_note=k.correction_note,
        evidence_source=k.evidence_source, notes=k.notes,
        created_at=k.created_at, updated_at=k.updated_at,
    )


def list_knowledge_records(
    db: Session,
    character_id: int | None = None,
    event_id: int | None = None,
    search: str = "",
) -> list[KnowledgeRecordRead]:
    stmt = select(CharacterKnowledgeRecord)
    if character_id is not None:
        stmt = stmt.where(CharacterKnowledgeRecord.character_id == character_id)
    if event_id is not None:
        stmt = stmt.where(CharacterKnowledgeRecord.event_id == event_id)
    if search.strip():
        q = f"%{search.strip()}%"
        stmt = stmt.where(or_(CharacterKnowledgeRecord.information_title.ilike(q), CharacterKnowledgeRecord.character_belief.ilike(q)))
    stmt = stmt.order_by(CharacterKnowledgeRecord.updated_at.desc(), CharacterKnowledgeRecord.id.desc())
    return [_knowledge_to_read(db, k) for k in db.scalars(stmt).all()]


def create_knowledge_record(db: Session, data: KnowledgeRecordCreate) -> KnowledgeRecordRead:
    if db.get(Character, data.character_id) is None:
        raise ValueError("Character not found.")
    now = utc_now()
    k = CharacterKnowledgeRecord(
        character_id=data.character_id, event_id=data.event_id,
        information_title=data.information_title.strip(),
        learned_date_label=data.learned_date_label.strip(),
        time_system_id=data.time_system_id, how_learned=data.how_learned,
        informed_by_character_id=data.informed_by_character_id,
        informed_by_label=data.informed_by_label.strip(),
        is_accurate=data.is_accurate, completeness=data.completeness,
        character_belief=data.character_belief.strip(),
        was_later_corrected=data.was_later_corrected,
        correction_note=data.correction_note.strip(),
        evidence_source=data.evidence_source.strip(), notes=data.notes.strip(),
        created_at=now, updated_at=now,
    )
    db.add(k)
    db.commit()
    db.refresh(k)
    return _knowledge_to_read(db, k)


def delete_knowledge_record(db: Session, rec_id: int) -> bool:
    k = db.get(CharacterKnowledgeRecord, rec_id)
    if k is None:
        return False
    db.delete(k)
    db.commit()
    return True


def get_character_timeline_summary(db: Session, char_id: int) -> CharacterTimelineSummary | None:
    exp = get_character_experienced_time(db, char_id)
    if exp is None:
        return None
    evs = list_events(db, character_id=char_id, limit=100)["items"]
    krecs = list_knowledge_records(db, character_id=char_id)
    return CharacterTimelineSummary(
        character_id=char_id,
        character_name=exp.character_name,
        experienced_time=exp,
        events=evs,
        knowledge_records=krecs,
    )


# ==================== DETERMINISTIC CONTINUITY & CHRONOLOGY WARNINGS ====================


def get_temporal_warnings(db: Session) -> list[ChronologyWarning]:
    warnings: list[ChronologyWarning] = []

    # 1. Circular event ordering across Before / After / Caused / Consequence Of
    graph: dict[int, set[int]] = {}
    rels = list(db.scalars(select(EventRelationship)).all())
    for r in rels:
        rt = r.relation_type.strip().lower()
        if rt in {"before", "caused"}:
            graph.setdefault(r.source_event_id, set()).add(r.target_event_id)
        elif rt in {"after", "consequence of"}:
            graph.setdefault(r.target_event_id, set()).add(r.source_event_id)

    reported_cycles: set[tuple[int, ...]] = set()
    for start in list(graph.keys()):
        q: deque[tuple[int, list[int]]] = deque([(start, [start])])
        while q:
            cur, path = q.popleft()
            for nxt in graph.get(cur, ()):
                if nxt == start:
                    key = tuple(sorted(set(path)))
                    if key not in reported_cycles:
                        reported_cycles.add(key)
                        names = [db.get(Event, eid).name for eid in path if db.get(Event, eid)]  # type: ignore[union-attr]
                        warnings.append(ChronologyWarning(
                            severity="error",
                            code="CIRCULAR_CHRONOLOGY",
                            message=f"Circular event ordering detected: {' → '.join(names)} → {names[0]}. Author review required (Storyverse never auto-rearranges events).",
                            entity_type="event",
                            entity_ids=list(key),
                        ))
                elif nxt not in path and len(path) < 10:
                    q.append((nxt, path + [nxt]))

    # 2. Disputed / conflicting timestamps on the same event
    for ev in db.scalars(select(Event)).all():
        ts_list = list(db.scalars(select(EventTimestamp).where(EventTimestamp.event_id == ev.id)).all())
        disputed = [t for t in ts_list if t.is_disputed]
        if disputed:
            warnings.append(ChronologyWarning(
                severity="warning",
                code="DISPUTED_TIMESTAMP",
                message=f"Event '{ev.name}' has {len(disputed)} disputed timestamp(s) preserved side by side.",
                entity_type="event",
                entity_ids=[ev.id],
            ))
        if ev.primary_date_label and not ev.primary_time_system_id:
            warnings.append(ChronologyWarning(
                severity="info",
                code="MISSING_TIME_SYSTEM",
                message=f"Event '{ev.name}' has a date label ('{ev.primary_date_label}') without an assigned Time System.",
                entity_type="event",
                entity_ids=[ev.id],
            ))
        if ev.date_precision == "Disputed":
            warnings.append(ChronologyWarning(
                severity="warning",
                code="DISPUTED_EVENT_DATE",
                message=f"Event '{ev.name}' is marked as having a disputed chronology.",
                entity_type="event",
                entity_ids=[ev.id],
            ))

    # 3. Ambiguous or non-constant time conversions
    for c in db.scalars(select(TimeConversion)).all():
        if c.is_ambiguous:
            warnings.append(ChronologyWarning(
                severity="warning",
                code="AMBIGUOUS_CONVERSION",
                message=f"Time conversion #{c.id} ({c.source_quantity} {c.source_unit} ↔ {c.target_quantity} {c.target_unit}) is flagged as ambiguous.",
                entity_type="time_conversion",
                entity_ids=[c.id],
            ))

    # 4. Inaccurate or uncorrected knowledge records
    for k in db.scalars(select(CharacterKnowledgeRecord)).all():
        if k.is_accurate == "Inaccurate" and not k.was_later_corrected:
            ch = db.get(Character, k.character_id)
            warnings.append(ChronologyWarning(
                severity="info",
                code="UNCORRECTED_FALSE_BELIEF",
                message=f"{ch.full_name if ch else 'Character'} currently holds an inaccurate belief about '{k.information_title}' (not yet corrected).",
                entity_type="knowledge",
                entity_ids=[k.id],
            ))

    # 5. Contradictory conflicting source dates
    for ev in db.scalars(select(Event)).all():
        srcs = [s.proposed_date_label.strip() for s in db.scalars(select(ChronologySource).where(ChronologySource.event_id == ev.id)).all() if s.proposed_date_label.strip()]
        if len(set(srcs)) > 1:
            warnings.append(ChronologyWarning(
                severity="warning",
                code="CONFLICTING_SOURCE_DATES",
                message=f"Event '{ev.name}' has conflicting proposed dates from sources: {', '.join(sorted(set(srcs)))}.",
                entity_type="event",
                entity_ids=[ev.id],
            ))

    return warnings
