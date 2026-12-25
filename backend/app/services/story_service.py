"""Service layer for Storyverse V0.8: Story & Chapter Manager."""

from __future__ import annotations

import difflib
import html as html_lib
import json
import re
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models.character import Character
from app.models.lore import LoreEntry
from app.models.part import Part
from app.models.project import Project
from app.models.relationship import Bloodline
from app.models.story import (
    Chapter,
    ChapterContent,
    ChapterTreatment,
    ProjectStructureLabel,
    Scene,
    SceneParticipant,
    StoryEntityLink,
    StoryRevision,
    TreatmentTemplate,
)
from app.models.timeline import CharacterKnowledgeRecord, Event, Timeline, TimeSystem
from app.models.world import Civilization, Location, Species
from app.schemas.story import (
    ChapterContentRead,
    ChapterContentSchema,
    ChapterContinuityResponse,
    ChapterContinuityWarning,
    ChapterCreate,
    ChapterDetailRead,
    ChapterSummaryRead,
    ChapterTreatmentSchema,
    ChapterUpdate,
    ImportChapterTextRequest,
    SceneCreate,
    SceneParticipantCreate,
    SceneParticipantRead,
    SceneRead,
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
from app.utils.time_utils import utc_now


class AutosaveConflictError(Exception):
    """Raised when autosave receives a stale version_seq."""


def _strip_html(raw: str) -> str:
    if not raw:
        return ""
    txt = re.sub(r"<br\s*/?>", "\n", raw, flags=re.IGNORECASE)
    txt = re.sub(r"</(p|div|h[1-6]|li|blockquote)>", "\n", txt, flags=re.IGNORECASE)
    txt = re.sub(r"<[^>]+>", "", txt)
    return html_lib.unescape(txt).strip()


def _count_words_chars(text: str) -> tuple[int, int]:
    cleaned = (text or "").strip()
    if not cleaned:
        return 0, 0
    return len(re.findall(r"\S+", cleaned)), len(cleaned)


def _text_to_html(text: str) -> str:
    if not text:
        return ""
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    return "\n".join(f"<p>{html_lib.escape(p).replace(chr(10), '<br>')}</p>" for p in paras)


def _resolve_entity(db: Session, entity_type: str, entity_id: int) -> tuple[str, str]:
    et = entity_type.strip().lower()
    mapping: dict[str, tuple[Any, str, str | None]] = {
        "character": (Character, "full_name", "canon_status"),
        "location": (Location, "name", "canon_status"),
        "lore": (LoreEntry, "name", "canon_status"),
        "faction": (LoreEntry, "name", "canon_status"),
        "technology": (LoreEntry, "name", "canon_status"),
        "artifact": (LoreEntry, "name", "canon_status"),
        "event": (Event, "name", "canon_status"),
        "bloodline": (Bloodline, "name", "canon_status"),
        "civilization": (Civilization, "name", "canon_status"),
        "species": (Species, "name", "canon_status"),
    }
    spec = mapping.get(et)
    if not spec:
        return f"{entity_type} #{entity_id}", ""
    obj = db.get(spec[0], entity_id)
    if obj is None:
        return f"(Deleted {entity_type} #{entity_id})", ""
    return str(getattr(obj, spec[1])), str(getattr(obj, spec[2]) or "") if spec[2] else ""


# ==================== STRUCTURE LABELS & TEMPLATES ====================


def get_structure_labels(db: Session, project_id: int) -> StructureLabelsSchema:
    row = db.scalar(select(ProjectStructureLabel).where(ProjectStructureLabel.project_id == project_id))
    if row is None:
        return StructureLabelsSchema()
    return StructureLabelsSchema(
        book_label=row.book_label, part_label=row.part_label,
        chapter_label=row.chapter_label, scene_label=row.scene_label,
    )


def save_structure_labels(db: Session, project_id: int, data: StructureLabelsSchema) -> StructureLabelsSchema:
    if db.get(Project, project_id) is None:
        raise ValueError("Project not found.")
    row = db.scalar(select(ProjectStructureLabel).where(ProjectStructureLabel.project_id == project_id))
    now = utc_now()
    if row is None:
        row = ProjectStructureLabel(project_id=project_id, updated_at=now, **data.model_dump())
        db.add(row)
    else:
        row.book_label = data.book_label.strip() or "Book"
        row.part_label = data.part_label.strip() or "Part"
        row.chapter_label = data.chapter_label.strip() or "Chapter"
        row.scene_label = data.scene_label.strip() or "Scene"
        row.updated_at = now
    db.commit()
    return get_structure_labels(db, project_id)


def list_treatment_templates(db: Session) -> list[TreatmentTemplateRead]:
    rows = db.scalars(select(TreatmentTemplate).order_by(TreatmentTemplate.name.asc())).all()
    return [
        TreatmentTemplateRead(
            id=r.id, name=r.name, description=r.description,
            sections=json.loads(r.sections_json or "[]"), created_at=r.created_at,
        )
        for r in rows
    ]


def create_treatment_template(db: Session, data: TreatmentTemplateCreate) -> TreatmentTemplateRead:
    nm = data.name.strip()
    if db.scalar(select(TreatmentTemplate).where(func.lower(TreatmentTemplate.name) == nm.lower())):
        raise ValueError(f"Template '{nm}' already exists.")
    r = TreatmentTemplate(
        name=nm, description=data.description.strip(),
        sections_json=json.dumps(data.sections, ensure_ascii=False), created_at=utc_now(),
    )
    db.add(r)
    db.commit()
    db.refresh(r)
    return TreatmentTemplateRead(
        id=r.id, name=r.name, description=r.description,
        sections=json.loads(r.sections_json or "[]"), created_at=r.created_at,
    )


def delete_treatment_template(db: Session, template_id: int) -> bool:
    r = db.get(TreatmentTemplate, template_id)
    if r is None:
        return False
    db.delete(r)
    db.commit()
    return True


# ==================== CHAPTERS ====================


def _ensure_content_and_treatment(db: Session, chapter_id: int) -> tuple[ChapterContent, ChapterTreatment]:
    cc = db.scalar(select(ChapterContent).where(ChapterContent.chapter_id == chapter_id))
    if cc is None:
        cc = ChapterContent(chapter_id=chapter_id, updated_at=utc_now())
        db.add(cc)
        db.flush()
    ct = db.scalar(select(ChapterTreatment).where(ChapterTreatment.chapter_id == chapter_id))
    if ct is None:
        ct = ChapterTreatment(chapter_id=chapter_id, updated_at=utc_now())
        db.add(ct)
        db.flush()
    return cc, ct


def _chapter_summary(db: Session, ch: Chapter) -> ChapterSummaryRead:
    proj = db.get(Project, ch.project_id)
    part = db.get(Part, ch.part_id) if ch.part_id else None
    pchar = db.get(Character, ch.primary_character_id) if ch.primary_character_id else None
    tl = db.get(Timeline, ch.timeline_id) if ch.timeline_id else None
    sc_cnt = int(db.scalar(select(func.count(Scene.id)).where(Scene.chapter_id == ch.id)) or 0)
    rev_cnt = int(db.scalar(select(func.count(StoryRevision.id)).where(StoryRevision.scope_type == "chapter", StoryRevision.scope_id == ch.id)) or 0)
    return ChapterSummaryRead(
        id=ch.id, project_id=ch.project_id, project_title=proj.title if proj else "",
        part_id=ch.part_id, part_title=part.title if part else None,
        chapter_code=ch.chapter_code, title=ch.title, chapter_number=ch.chapter_number,
        reading_order_num=ch.reading_order_num, description=ch.description, summary=ch.summary,
        status=ch.status, importance=ch.importance, canon_status=ch.canon_status, tags=ch.tags,
        word_count=ch.word_count, char_count=ch.char_count, pov_mode=ch.pov_mode, tense=ch.tense,
        primary_character_id=ch.primary_character_id,
        primary_character_name=pchar.full_name if pchar else None,
        timeline_id=ch.timeline_id, timeline_name=tl.name if tl else None,
        chronology_label=ch.chronology_label, narrative_type=ch.narrative_type,
        is_nonlinear=ch.is_nonlinear, scene_count=sc_cnt, revision_count=rev_cnt,
        version_seq=ch.version_seq, created_at=ch.created_at, updated_at=ch.updated_at,
    )


def _scene_to_read(db: Session, sc: Scene) -> SceneRead:
    loc = db.get(Location, sc.location_id) if sc.location_id else None
    ev = db.get(Event, sc.event_id) if sc.event_id else None
    ts = db.get(TimeSystem, sc.time_system_id) if sc.time_system_id else None
    pov = db.get(Character, sc.pov_character_id) if sc.pov_character_id else None
    parts = []
    for p in db.scalars(select(SceneParticipant).where(SceneParticipant.scene_id == sc.id).order_by(SceneParticipant.id.asc())).all():
        c = db.get(Character, p.character_id)
        parts.append(SceneParticipantRead(
            id=p.id, scene_id=p.scene_id, character_id=p.character_id,
            character_name=c.full_name if c else "(Deleted)",
            character_status=c.status if c else "",
            role=p.role, custom_role_note=p.custom_role_note,
            is_first_appearance=p.is_first_appearance, is_mentioned_only=p.is_mentioned_only,
            notes=p.notes,
        ))
    return SceneRead(
        id=sc.id, chapter_id=sc.chapter_id, scene_number=sc.scene_number, title=sc.title,
        summary=sc.summary, purpose=sc.purpose, location_id=sc.location_id,
        location_name=loc.name if loc else None, event_id=sc.event_id,
        event_name=ev.name if ev else None, time_system_id=sc.time_system_id,
        time_system_name=ts.name if ts else None, time_label=sc.time_label,
        chronology_type=sc.chronology_type, pov_character_id=sc.pov_character_id,
        pov_character_name=pov.full_name if pov else None,
        narrative_perspective=sc.narrative_perspective, tense=sc.tense,
        narrator_label=sc.narrator_label, tone=sc.tone, status=sc.status,
        draft_html=sc.draft_html, draft_text=sc.draft_text, word_count=sc.word_count,
        notes=sc.notes, version_seq=sc.version_seq, participants=parts,
        created_at=sc.created_at, updated_at=sc.updated_at,
    )


def list_chapters(
    db: Session,
    project_id: int | None = None,
    part_id: int | None = None,
    status: str = "",
    canon_status: str = "",
    timeline_id: int | None = None,
    search: str = "",
    sort: str = "number_asc",
    limit: int = 100,
    offset: int = 0,
) -> dict[str, Any]:
    stmt = select(Chapter)
    if project_id is not None:
        stmt = stmt.where(Chapter.project_id == project_id)
    if part_id is not None:
        stmt = stmt.where(Chapter.part_id == part_id)
    if status:
        stmt = stmt.where(Chapter.status == status)
    if canon_status:
        stmt = stmt.where(Chapter.canon_status == canon_status)
    if timeline_id is not None:
        stmt = stmt.where(Chapter.timeline_id == timeline_id)
    if search.strip():
        q = f"%{search.strip()}%"
        content_matches = select(ChapterContent.chapter_id).where(ChapterContent.prose_text.ilike(q))
        stmt = stmt.where(or_(Chapter.title.ilike(q), Chapter.chapter_code.ilike(q), Chapter.summary.ilike(q), Chapter.tags.ilike(q), Chapter.id.in_(content_matches)))

    if sort == "reading_order":
        stmt = stmt.order_by(Chapter.reading_order_num.asc().nulls_last(), Chapter.chapter_number.asc())
    elif sort == "updated_desc":
        stmt = stmt.order_by(Chapter.updated_at.desc(), Chapter.id.desc())
    elif sort == "words_desc":
        stmt = stmt.order_by(Chapter.word_count.desc())
    else:
        stmt = stmt.order_by(Chapter.chapter_number.asc(), Chapter.id.asc())

    rows = list(db.scalars(stmt).all())
    total = len(rows)
    return {"total": total, "items": [_chapter_summary(db, ch) for ch in rows[offset : offset + limit]]}


def get_chapter_detail(db: Session, chapter_id: int) -> ChapterDetailRead | None:
    ch = db.get(Chapter, chapter_id)
    if ch is None:
        return None
    cc, ct = _ensure_content_and_treatment(db, ch.id)
    db.commit()
    summary = _chapter_summary(db, ch)
    scenes = [
        _scene_to_read(db, s)
        for s in db.scalars(select(Scene).where(Scene.chapter_id == ch.id).order_by(Scene.scene_number.asc(), Scene.id.asc())).all()
    ]
    links = []
    for lk in db.scalars(select(StoryEntityLink).where(StoryEntityLink.scope_type == "chapter", StoryEntityLink.scope_id == ch.id)).all():
        lbl, cs = _resolve_entity(db, lk.entity_type, lk.entity_id)
        links.append(StoryEntityLinkRead(
            id=lk.id, scope_type=lk.scope_type, scope_id=lk.scope_id,
            entity_type=lk.entity_type, entity_id=lk.entity_id,
            link_role=lk.link_role, notes=lk.notes, entity_label=lbl,
            canon_status=cs, created_at=lk.created_at,
        ))
    # Prev/next navigation by publication chapter_number
    siblings = list(db.scalars(select(Chapter.id).where(Chapter.project_id == ch.project_id).order_by(Chapter.chapter_number.asc(), Chapter.id.asc())).all())
    idx = siblings.index(ch.id) if ch.id in siblings else -1
    prev_id = siblings[idx - 1] if idx > 0 else None
    next_id = siblings[idx + 1] if (0 <= idx < len(siblings) - 1) else None
    return ChapterDetailRead(
        **summary.model_dump(),
        narrative_perspective=ch.narrative_perspective,
        narrator_label=ch.narrator_label, tone=ch.tone,
        content=ChapterContentRead(
            chapter_id=ch.id, synopsis=cc.synopsis, prose_html=cc.prose_html,
            prose_text=cc.prose_text, author_notes=cc.author_notes,
            continuity_notes=cc.continuity_notes, revision_notes=cc.revision_notes,
            word_count=ch.word_count, char_count=ch.char_count,
            version_seq=ch.version_seq, updated_at=cc.updated_at,
        ),
        treatment=ChapterTreatmentSchema(
            template_name=ct.template_name,
            one_paragraph_outline=ct.one_paragraph_outline,
            detailed_treatment=ct.detailed_treatment,
            scene_by_scene_treatment=ct.scene_by_scene_treatment,
            character_focus_treatment=ct.character_focus_treatment,
            plot_focus_treatment=ct.plot_focus_treatment,
            conflict_resolution=ct.conflict_resolution,
            objectives=ct.objectives, setup_payoff=ct.setup_payoff,
            foreshadowing=ct.foreshadowing, revelations=ct.revelations,
            emotional_progression=ct.emotional_progression, consequences=ct.consequences,
            custom_sections=json.loads(ct.custom_sections_json or "[]"),
        ),
        scenes=scenes, entity_links=links,
        prev_chapter_id=prev_id, next_chapter_id=next_id,
    )


def create_chapter(db: Session, data: ChapterCreate) -> ChapterDetailRead:
    if db.get(Project, data.project_id) is None:
        raise ValueError("Project not found.")
    max_num = db.scalar(select(func.max(Chapter.chapter_number)).where(Chapter.project_id == data.project_id)) or 0
    num = data.chapter_number if (data.chapter_number and data.chapter_number >= 1) else int(max_num) + 1
    now = utc_now()
    ch = Chapter(
        project_id=data.project_id, part_id=data.part_id,
        chapter_code=data.chapter_code.strip() or f"CH-{num:03d}",
        title=data.title.strip(), chapter_number=num,
        reading_order_num=data.reading_order_num if data.reading_order_num is not None else float(num),
        description=data.description.strip(), summary=data.summary.strip(),
        status=data.status, importance=data.importance, canon_status=data.canon_status,
        tags=data.tags.strip(), pov_mode=data.pov_mode,
        narrative_perspective=data.narrative_perspective.strip(), tense=data.tense,
        narrator_label=data.narrator_label.strip(), tone=data.tone.strip(),
        primary_character_id=data.primary_character_id, timeline_id=data.timeline_id,
        chronology_label=data.chronology_label.strip(), narrative_type=data.narrative_type,
        is_nonlinear=data.is_nonlinear, version_seq=1, created_at=now, updated_at=now,
    )
    db.add(ch)
    db.flush()
    _ensure_content_and_treatment(db, ch.id)
    db.commit()
    return get_chapter_detail(db, ch.id)  # type: ignore[return-value]


def update_chapter(db: Session, chapter_id: int, data: ChapterUpdate) -> ChapterDetailRead | None:
    ch = db.get(Chapter, chapter_id)
    if ch is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if isinstance(v, str):
            v = v.strip()
        setattr(ch, k, v)
    ch.updated_at = utc_now()
    db.commit()
    return get_chapter_detail(db, ch.id)


def delete_chapter(db: Session, chapter_id: int) -> bool:
    ch = db.get(Chapter, chapter_id)
    if ch is None:
        return False
    db.delete(ch)
    db.commit()
    return True


def reorder_chapters(db: Session, chapter_ids: list[int]) -> None:
    for idx, cid in enumerate(chapter_ids, start=1):
        ch = db.get(Chapter, cid)
        if ch:
            ch.chapter_number = idx
            ch.updated_at = utc_now()
    db.commit()


def save_chapter_content(db: Session, chapter_id: int, data: ChapterContentSchema) -> ChapterContentRead:
    ch = db.get(Chapter, chapter_id)
    if ch is None:
        raise ValueError("Chapter not found.")
    if data.expected_version_seq is not None and data.expected_version_seq != ch.version_seq:
        raise AutosaveConflictError(
            f"Save conflict: this chapter was updated elsewhere (server v{ch.version_seq} vs your v{data.expected_version_seq}). Your local text was preserved."
        )
    cc, _ = _ensure_content_and_treatment(db, ch.id)
    plain = data.prose_text if data.prose_text else _strip_html(data.prose_html)
    wc, cc_len = _count_words_chars(plain)
    cc.synopsis = data.synopsis
    cc.prose_html = data.prose_html
    cc.prose_text = plain
    cc.author_notes = data.author_notes
    cc.continuity_notes = data.continuity_notes
    cc.revision_notes = data.revision_notes
    cc.updated_at = utc_now()
    ch.word_count = wc
    ch.char_count = cc_len
    ch.version_seq += 1
    ch.updated_at = cc.updated_at
    db.commit()
    return ChapterContentRead(
        chapter_id=ch.id, synopsis=cc.synopsis, prose_html=cc.prose_html,
        prose_text=cc.prose_text, author_notes=cc.author_notes,
        continuity_notes=cc.continuity_notes, revision_notes=cc.revision_notes,
        word_count=ch.word_count, char_count=ch.char_count,
        version_seq=ch.version_seq, updated_at=cc.updated_at,
    )


def save_chapter_treatment(db: Session, chapter_id: int, data: ChapterTreatmentSchema) -> ChapterTreatmentSchema:
    ch = db.get(Chapter, chapter_id)
    if ch is None:
        raise ValueError("Chapter not found.")
    _, ct = _ensure_content_and_treatment(db, ch.id)
    payload = data.model_dump()
    custom_secs = payload.pop("custom_sections", [])
    for k, v in payload.items():
        setattr(ct, k, v)
    ct.custom_sections_json = json.dumps(custom_secs, ensure_ascii=False)
    ct.updated_at = utc_now()
    ch.updated_at = ct.updated_at
    db.commit()
    return data


# ==================== SCENES ====================


def create_scene(db: Session, chapter_id: int, data: SceneCreate) -> SceneRead:
    ch = db.get(Chapter, chapter_id)
    if ch is None:
        raise ValueError("Chapter not found.")
    max_num = db.scalar(select(func.max(Scene.scene_number)).where(Scene.chapter_id == chapter_id)) or 0
    num = data.scene_number if (data.scene_number and data.scene_number >= 1) else int(max_num) + 1
    plain = data.draft_text if data.draft_text else _strip_html(data.draft_html)
    wc, _ = _count_words_chars(plain)
    now = utc_now()
    sc = Scene(
        chapter_id=chapter_id, scene_number=num, title=data.title.strip(),
        summary=data.summary.strip(), purpose=data.purpose.strip(),
        location_id=data.location_id, event_id=data.event_id,
        time_system_id=data.time_system_id, time_label=data.time_label.strip(),
        chronology_type=data.chronology_type, pov_character_id=data.pov_character_id,
        narrative_perspective=data.narrative_perspective.strip(), tense=data.tense.strip(),
        narrator_label=data.narrator_label.strip(), tone=data.tone.strip(),
        status=data.status, draft_html=data.draft_html, draft_text=plain,
        word_count=wc, notes=data.notes.strip(), version_seq=1, created_at=now, updated_at=now,
    )
    db.add(sc)
    ch.updated_at = now
    db.commit()
    db.refresh(sc)
    return _scene_to_read(db, sc)


def update_scene(db: Session, scene_id: int, data: SceneUpdate) -> SceneRead | None:
    sc = db.get(Scene, scene_id)
    if sc is None:
        return None
    updates = data.model_dump(exclude_unset=True)
    exp_seq = updates.pop("expected_version_seq", None)
    if exp_seq is not None and exp_seq != sc.version_seq:
        raise AutosaveConflictError("Scene autosave conflict; newer content exists on server.")
    for k, v in updates.items():
        setattr(sc, k, v)
    if "draft_html" in updates or "draft_text" in updates:
        plain = updates.get("draft_text") or _strip_html(sc.draft_html)
        sc.draft_text = plain
        sc.word_count, _ = _count_words_chars(plain)
        sc.version_seq += 1
    sc.updated_at = utc_now()
    db.commit()
    db.refresh(sc)
    return _scene_to_read(db, sc)


def delete_scene(db: Session, scene_id: int) -> bool:
    sc = db.get(Scene, scene_id)
    if sc is None:
        return False
    db.delete(sc)
    db.commit()
    return True


def reorder_scenes(db: Session, scene_ids: list[int]) -> None:
    for idx, sid in enumerate(scene_ids, start=1):
        sc = db.get(Scene, sid)
        if sc:
            sc.scene_number = idx
            sc.updated_at = utc_now()
    db.commit()


def duplicate_scene(db: Session, scene_id: int) -> SceneRead:
    sc = db.get(Scene, scene_id)
    if sc is None:
        raise ValueError("Scene not found.")
    max_num = db.scalar(select(func.max(Scene.scene_number)).where(Scene.chapter_id == sc.chapter_id)) or 0
    now = utc_now()
    dup = Scene(
        chapter_id=sc.chapter_id, scene_number=int(max_num) + 1, title=f"{sc.title} (Copy)",
        summary=sc.summary, purpose=sc.purpose, location_id=sc.location_id, event_id=sc.event_id,
        time_system_id=sc.time_system_id, time_label=sc.time_label, chronology_type=sc.chronology_type,
        pov_character_id=sc.pov_character_id, narrative_perspective=sc.narrative_perspective,
        tense=sc.tense, narrator_label=sc.narrator_label, tone=sc.tone, status="Planned",
        draft_html=sc.draft_html, draft_text=sc.draft_text, word_count=sc.word_count,
        notes=sc.notes, version_seq=1, created_at=now, updated_at=now,
    )
    db.add(dup)
    db.commit()
    db.refresh(dup)
    return _scene_to_read(db, dup)


def split_scene(db: Session, scene_id: int, split_index: int | None = None, new_title: str = "") -> list[SceneRead]:
    sc = db.get(Scene, scene_id)
    if sc is None:
        raise ValueError("Scene not found.")
    txt = sc.draft_text or _strip_html(sc.draft_html)
    cut = split_index if (split_index is not None and 0 < split_index < len(txt)) else len(txt) // 2
    part_a = txt[:cut].strip()
    part_b = txt[cut:].strip()
    sc.draft_text = part_a
    sc.draft_html = _text_to_html(part_a)
    sc.word_count, _ = _count_words_chars(part_a)
    sc.version_seq += 1
    sc.updated_at = utc_now()
    new_sc = Scene(
        chapter_id=sc.chapter_id, scene_number=sc.scene_number + 1,
        title=new_title.strip() or f"{sc.title} (Part 2)",
        summary=sc.summary, location_id=sc.location_id, event_id=sc.event_id,
        time_system_id=sc.time_system_id, time_label=sc.time_label, chronology_type=sc.chronology_type,
        pov_character_id=sc.pov_character_id, status=sc.status,
        draft_text=part_b, draft_html=_text_to_html(part_b),
        word_count=_count_words_chars(part_b)[0], version_seq=1,
        created_at=utc_now(), updated_at=utc_now(),
    )
    db.add(new_sc)
    db.flush()
    ordered = list(db.scalars(select(Scene).where(Scene.chapter_id == sc.chapter_id).order_by(Scene.scene_number.asc(), Scene.id.asc())).all())
    for i, item in enumerate(ordered, start=1):
        item.scene_number = i
    db.commit()
    db.refresh(sc)
    db.refresh(new_sc)
    return [_scene_to_read(db, sc), _scene_to_read(db, new_sc)]


def combine_scenes(db: Session, scene_id: int, other_scene_id: int) -> SceneRead:
    if scene_id == other_scene_id:
        raise ValueError("Cannot combine a scene with itself.")
    a = db.get(Scene, scene_id)
    b = db.get(Scene, other_scene_id)
    if a is None or b is None:
        raise ValueError("Both scenes must exist.")
    combined_txt = "\n\n".join([x for x in (a.draft_text, b.draft_text) if x])
    a.draft_text = combined_txt
    a.draft_html = "\n".join([x for x in (a.draft_html, b.draft_html) if x]) or _text_to_html(combined_txt)
    a.word_count, _ = _count_words_chars(combined_txt)
    a.version_seq += 1
    a.updated_at = utc_now()
    db.delete(b)
    db.commit()
    db.refresh(a)
    return _scene_to_read(db, a)


def add_scene_participant(db: Session, scene_id: int, data: SceneParticipantCreate) -> SceneParticipantRead:
    if db.get(Scene, scene_id) is None or db.get(Character, data.character_id) is None:
        raise ValueError("Scene and character must exist.")
    dup = db.scalar(select(SceneParticipant).where(
        SceneParticipant.scene_id == scene_id, SceneParticipant.character_id == data.character_id,
        func.lower(SceneParticipant.role) == data.role.strip().lower(),
    ))
    if dup:
        raise ValueError("Participant link with that role already exists.")
    p = SceneParticipant(
        scene_id=scene_id, character_id=data.character_id, role=data.role.strip(),
        custom_role_note=data.custom_role_note.strip(),
        is_first_appearance=data.is_first_appearance, is_mentioned_only=data.is_mentioned_only,
        notes=data.notes.strip(), created_at=utc_now(),
    )
    db.add(p)
    db.commit()
    db.refresh(p)
    c = db.get(Character, p.character_id)
    return SceneParticipantRead(
        id=p.id, scene_id=p.scene_id, character_id=p.character_id,
        character_name=c.full_name if c else "(Deleted)", character_status=c.status if c else "",
        role=p.role, custom_role_note=p.custom_role_note,
        is_first_appearance=p.is_first_appearance, is_mentioned_only=p.is_mentioned_only, notes=p.notes,
    )


def delete_scene_participant(db: Session, part_id: int) -> bool:
    p = db.get(SceneParticipant, part_id)
    if p is None:
        return False
    db.delete(p)
    db.commit()
    return True


# ==================== ENTITY LINKS & REVISIONS ====================


def add_entity_link(db: Session, data: StoryEntityLinkCreate) -> StoryEntityLinkRead:
    dup = db.scalar(select(StoryEntityLink).where(
        StoryEntityLink.scope_type == data.scope_type, StoryEntityLink.scope_id == data.scope_id,
        func.lower(StoryEntityLink.entity_type) == data.entity_type.strip().lower(),
        StoryEntityLink.entity_id == data.entity_id,
    ))
    if dup:
        raise ValueError("This entity is already linked.")
    lk = StoryEntityLink(
        scope_type=data.scope_type, scope_id=data.scope_id,
        entity_type=data.entity_type.strip().lower(), entity_id=data.entity_id,
        link_role=data.link_role.strip() or "Referenced", notes=data.notes.strip(), created_at=utc_now(),
    )
    db.add(lk)
    db.commit()
    db.refresh(lk)
    lbl, cs = _resolve_entity(db, lk.entity_type, lk.entity_id)
    return StoryEntityLinkRead(
        id=lk.id, scope_type=lk.scope_type, scope_id=lk.scope_id,
        entity_type=lk.entity_type, entity_id=lk.entity_id,
        link_role=lk.link_role, notes=lk.notes, entity_label=lbl,
        canon_status=cs, created_at=lk.created_at,
    )


def delete_entity_link(db: Session, link_id: int) -> bool:
    lk = db.get(StoryEntityLink, link_id)
    if lk is None:
        return False
    db.delete(lk)
    db.commit()
    return True


def save_revision(db: Session, data: StoryRevisionCreate) -> StoryRevisionRead:
    if data.scope_type == "chapter":
        ch = db.get(Chapter, data.scope_id)
        if ch is None:
            raise ValueError("Chapter not found.")
        cc, _ = _ensure_content_and_treatment(db, ch.id)
        c_html, c_txt, wc = cc.prose_html, cc.prose_text, ch.word_count
    else:
        sc = db.get(Scene, data.scope_id)
        if sc is None:
            raise ValueError("Scene not found.")
        c_html, c_txt, wc = sc.draft_html, sc.draft_text, sc.word_count

    max_rev = db.scalar(select(func.max(StoryRevision.revision_number)).where(
        StoryRevision.scope_type == data.scope_type, StoryRevision.scope_id == data.scope_id
    )) or 0
    num = int(max_rev) + 1
    rev = StoryRevision(
        scope_type=data.scope_type, scope_id=data.scope_id,
        revision_number=num, revision_label=data.revision_label.strip() or f"Revision {num}",
        is_alternate_draft=data.is_alternate_draft,
        content_html=c_html, content_text=c_txt, word_count=wc,
        revision_notes=data.revision_notes.strip(), created_at=utc_now(),
    )
    db.add(rev)
    db.commit()
    db.refresh(rev)
    return StoryRevisionRead.model_validate(rev, from_attributes=True)


def list_revisions(db: Session, scope_type: str, scope_id: int) -> list[StoryRevisionRead]:
    rows = db.scalars(select(StoryRevision).where(
        StoryRevision.scope_type == scope_type, StoryRevision.scope_id == scope_id
    ).order_by(StoryRevision.revision_number.desc(), StoryRevision.id.desc())).all()
    return [StoryRevisionRead.model_validate(r, from_attributes=True) for r in rows]


def compare_revisions(db: Session, rev_a_id: int, rev_b_id: int) -> dict[str, Any]:
    a = db.get(StoryRevision, rev_a_id)
    b = db.get(StoryRevision, rev_b_id)
    if a is None or b is None:
        raise ValueError("Both revisions must exist.")
    diff = list(difflib.unified_diff(
        (a.content_text or "").splitlines(),
        (b.content_text or "").splitlines(),
        fromfile=a.revision_label, tofile=b.revision_label, lineterm="",
    ))
    return {
        "rev_a": a.revision_label, "rev_b": b.revision_label,
        "word_delta": b.word_count - a.word_count, "diff_lines": diff,
    }


def restore_revision(db: Session, revision_id: int) -> dict[str, Any]:
    rev = db.get(StoryRevision, revision_id)
    if rev is None:
        raise ValueError("Revision not found.")
    # Archive current draft first so nothing is ever lost
    save_revision(db, StoryRevisionCreate(
        scope_type=rev.scope_type, scope_id=rev.scope_id,
        revision_label=f"Auto-backup before restoring {rev.revision_label}",
    ))
    if rev.scope_type == "chapter":
        ch = db.get(Chapter, rev.scope_id)
        if ch is None:
            raise ValueError("Chapter not found.")
        save_chapter_content(db, ch.id, ChapterContentSchema(
            prose_html=rev.content_html, prose_text=rev.content_text,
        ))
    else:
        sc = db.get(Scene, rev.scope_id)
        if sc is None:
            raise ValueError("Scene not found.")
        update_scene(db, sc.id, SceneUpdate(draft_html=rev.content_html, draft_text=rev.content_text))
    return {"restored": True, "revision_label": rev.revision_label}


# ==================== CONTINUITY PREVIEW & PROGRESS ====================


def get_chapter_continuity(db: Session, chapter_id: int) -> ChapterContinuityResponse | None:
    ch = db.get(Chapter, chapter_id)
    if ch is None:
        return None
    warnings: list[ChapterContinuityWarning] = []
    char_ids: set[int] = set()
    if ch.primary_character_id:
        char_ids.add(ch.primary_character_id)

    scenes = list(db.scalars(select(Scene).where(Scene.chapter_id == ch.id)).all())
    events_out: list[dict[str, Any]] = []
    locations_out: list[dict[str, Any]] = []
    lore_out: list[dict[str, Any]] = []
    seen_ev: set[int] = set()
    seen_loc: set[int] = set()
    seen_lore: set[int] = set()

    for sc in scenes:
        if sc.pov_character_id:
            char_ids.add(sc.pov_character_id)
        for p in db.scalars(select(SceneParticipant).where(SceneParticipant.scene_id == sc.id)).all():
            char_ids.add(p.character_id)
            if not p.is_mentioned_only:
                c = db.get(Character, p.character_id)
                if c and c.status.lower() == "deceased":
                    warnings.append(ChapterContinuityWarning(
                        severity="warning", code="DECEASED_CHARACTER_PRESENT",
                        message=f"Scene {sc.scene_number} ('{sc.title}'): '{c.full_name}' has status Deceased (verify flashback/resurrection).",
                    ))
        if sc.location_id and sc.location_id not in seen_loc:
            seen_loc.add(sc.location_id)
            loc = db.get(Location, sc.location_id)
            if loc:
                locations_out.append({"id": loc.id, "name": loc.name, "location_type": loc.location_type, "canon_status": loc.canon_status})
        if sc.event_id and sc.event_id not in seen_ev:
            seen_ev.add(sc.event_id)
            ev = db.get(Event, sc.event_id)
            if ev:
                events_out.append({"id": ev.id, "name": ev.name, "date_label": ev.primary_date_label, "precision": ev.date_precision, "canon_status": ev.canon_status})
                if ev.date_precision == "Disputed":
                    warnings.append(ChapterContinuityWarning(
                        severity="warning", code="DISPUTED_EVENT_DATE",
                        message=f"Linked event '{ev.name}' has a disputed chronology.",
                    ))
        if sc.chronology_type != "Standard" and not sc.time_label:
            warnings.append(ChapterContinuityWarning(
                severity="info", code="NONLINEAR_MISSING_TIME",
                message=f"Scene {sc.scene_number} is marked '{sc.chronology_type}' without a time/date label.",
            ))

    for lk in db.scalars(select(StoryEntityLink).where(StoryEntityLink.scope_type == "chapter", StoryEntityLink.scope_id == ch.id)).all():
        et = lk.entity_type.lower()
        if et == "character":
            char_ids.add(lk.entity_id)
        elif et in {"lore", "faction", "technology", "artifact"} and lk.entity_id not in seen_lore:
            seen_lore.add(lk.entity_id)
            le = db.get(LoreEntry, lk.entity_id)
            if le:
                lore_out.append({"id": le.id, "name": le.name, "category": le.category, "canon_status": le.canon_status})
                if le.canon_status in {"Deprecated", "Non-Canon"}:
                    warnings.append(ChapterContinuityWarning(
                        severity="warning", code="DEPRECATED_OR_NONCANON_LORE",
                        message=f"Chapter references {le.canon_status} lore entry '{le.name}'.",
                    ))
        elif et == "location" and lk.entity_id not in seen_loc:
            seen_loc.add(lk.entity_id)
            loc = db.get(Location, lk.entity_id)
            if loc:
                locations_out.append({"id": loc.id, "name": loc.name, "location_type": loc.location_type, "canon_status": loc.canon_status})
        elif et == "event" and lk.entity_id not in seen_ev:
            seen_ev.add(lk.entity_id)
            ev = db.get(Event, lk.entity_id)
            if ev:
                events_out.append({"id": ev.id, "name": ev.name, "date_label": ev.primary_date_label, "precision": ev.date_precision, "canon_status": ev.canon_status})

    chars_out = []
    for cid in sorted(char_ids):
        c = db.get(Character, cid)
        if not c:
            continue
        klist = [
            {"title": k.information_title, "how_learned": k.how_learned, "is_accurate": k.is_accurate, "learned_date": k.learned_date_label}
            for k in db.scalars(select(CharacterKnowledgeRecord).where(CharacterKnowledgeRecord.character_id == cid)).all()
        ]
        chars_out.append({"id": c.id, "full_name": c.full_name, "status": c.status, "knowledge": klist})

    return ChapterContinuityResponse(
        chapter_id=ch.id, chapter_title=ch.title,
        characters=chars_out, events=events_out, locations=locations_out, lore=lore_out, warnings=warnings,
    )


def get_story_progress(db: Session, project_id: int | None = None, series_id: int | None = None) -> StoryProgressResponse:
    stmt = select(Chapter)
    scope = "all"
    scope_id = None
    if project_id is not None:
        stmt = stmt.where(Chapter.project_id == project_id)
        scope, scope_id = "project", project_id
    elif series_id is not None:
        proj_ids = select(Project.id).where(Project.series_id == series_id)
        stmt = stmt.where(Chapter.project_id.in_(proj_ids))
        scope, scope_id = "series", series_id

    chapters = list(db.scalars(stmt.order_by(Chapter.updated_at.desc())).all())
    total = len(chapters)
    planned = sum(1 for c in chapters if c.status == "Planned")
    outlined = sum(1 for c in chapters if c.status == "Outlined")
    drafted = sum(1 for c in chapters if c.status in {"In Progress", "Draft Complete", "Under Revision", "Reviewed", "Finalized", "Published"})
    finalized = sum(1 for c in chapters if c.status in {"Finalized", "Published"})
    awaiting = sum(1 for c in chapters if c.status == "Under Revision")
    words = sum(c.word_count for c in chapters)
    avg_w = int(words / total) if total else 0
    ch_ids = [c.id for c in chapters]
    sc_cnt = int(db.scalar(select(func.count(Scene.id)).where(Scene.chapter_id.in_(ch_ids))) or 0) if ch_ids else 0
    pct = round((finalized / total) * 100.0, 1) if total else 0.0
    return StoryProgressResponse(
        scope=scope, scope_id=scope_id, total_chapters=total,
        planned_chapters=planned, outlined_chapters=outlined, drafted_chapters=drafted,
        finalized_chapters=finalized, awaiting_revision=awaiting, total_words=words,
        average_chapter_words=avg_w, scene_count=sc_cnt, completion_pct=pct,
        recent_chapters=[_chapter_summary(db, c) for c in chapters[:6]],
    )


# ==================== TXT / MARKDOWN IMPORT & EXPORT ====================


def import_chapter_text(db: Session, req: ImportChapterTextRequest) -> dict[str, Any]:
    raw = req.content or ""
    inferred_title = req.title.strip()
    if not inferred_title:
        m = re.match(r"^\s*#\s+(.+)$", raw, flags=re.MULTILINE)
        inferred_title = m.group(1).strip() if m else re.sub(r"\.(txt|md|markdown)$", "", req.filename, flags=re.IGNORECASE).strip() or "Imported Chapter"
    wc, cc = _count_words_chars(raw)
    dup = db.scalar(select(Chapter).where(Chapter.project_id == req.project_id, func.lower(Chapter.title) == inferred_title.lower()))
    if not req.commit:
        return {
            "preview": True, "title": inferred_title, "word_count": wc, "char_count": cc,
            "is_duplicate": dup is not None, "excerpt": raw[:320],
        }
    if dup and req.duplicate_strategy == "skip":
        return {"skipped": True, "title": inferred_title, "chapter_id": dup.id}
    final_title = f"{inferred_title} (Imported)" if dup else inferred_title
    ch = create_chapter(db, ChapterCreate(project_id=req.project_id, part_id=req.part_id, title=final_title, status="Draft Complete"))
    save_chapter_content(db, ch.id, ChapterContentSchema(prose_html=_text_to_html(raw), prose_text=raw))
    return {"imported": True, "title": final_title, "chapter_id": ch.id, "word_count": wc}


def export_chapter_markdown(db: Session, chapter_id: int) -> tuple[str, str]:
    d = get_chapter_detail(db, chapter_id)
    if d is None:
        raise ValueError("Chapter not found.")
    lines = [f"# Chapter {d.chapter_number}: {d.title}", ""]
    if d.content.synopsis:
        lines += ["## Synopsis", d.content.synopsis, ""]
    if d.treatment.detailed_treatment:
        lines += ["## Treatment", d.treatment.detailed_treatment, ""]
    lines += ["## Draft", d.content.prose_text or _strip_html(d.content.prose_html), ""]
    if d.scenes:
        lines += ["## Scenes", ""]
        for s in d.scenes:
            lines += [f"### Scene {s.scene_number}: {s.title}", s.summary or s.draft_text, ""]
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", d.title).strip("_") or f"chapter_{d.id}"
    return f"{safe_name}.md", "\n".join(lines)


def export_book_markdown(db: Session, project_id: int, part_id: int | None = None) -> tuple[str, str]:
    proj = db.get(Project, project_id)
    if proj is None:
        raise ValueError("Project not found.")
    stmt = select(Chapter).where(Chapter.project_id == project_id)
    if part_id is not None:
        stmt = stmt.where(Chapter.part_id == part_id)
    stmt = stmt.order_by(Chapter.chapter_number.asc(), Chapter.id.asc())
    lines = [f"# {proj.title}", ""]
    for ch in db.scalars(stmt).all():
        cc, _ = _ensure_content_and_treatment(db, ch.id)
        lines += [f"## Chapter {ch.chapter_number}: {ch.title}", "", cc.prose_text or _strip_html(cc.prose_html), "", "---", ""]
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", proj.title).strip("_") or f"book_{project_id}"
    return f"{safe_name}.md", "\n".join(lines)
