"""Service layer for Storyverse V0.5 Lore Database, Canon Management, Version History, and FTS5."""

from __future__ import annotations

import json
import re
from typing import Any

from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session, joinedload

import app.config as config
from app.models.character import Character
from app.models.lore import (
    ArtifactHistoryEvent,
    LoreCategory,
    LoreEntityAssociation,
    LoreEntry,
    LoreReference,
    LoreRelationship,
    LoreVersion,
)
from app.models.project import Project
from app.models.series import Series
from app.models.universe import Universe
from app.models.world import Civilization, Location, Species
from app.schemas.lore import (
    ArtifactHistoryCreate,
    ArtifactHistoryRead,
    CustomFieldDefinition,
    LoreAssociationCreate,
    LoreAssociationRead,
    LoreCategoryCreate,
    LoreCategoryRead,
    LoreCreate,
    LoreDetailRead,
    LoreReferenceCreate,
    LoreReferenceRead,
    LoreRelationshipCreate,
    LoreRelationshipRead,
    LoreSummaryRead,
    LoreUpdate,
    LoreVersionRead,
)
from app.utils.time_utils import utc_now


# ---------- Categories ----------

def ensure_preset_categories(db: Session) -> None:
    existing = {n.lower() for n in db.scalars(select(LoreCategory.name)).all()}
    added = False
    now = utc_now()
    for name, desc in config.PRESET_LORE_CATEGORIES:
        if name.lower() not in existing:
            db.add(LoreCategory(name=name, description=desc, is_custom=False, field_definitions_json="[]", created_at=now))
            added = True
    if added:
        db.commit()


def _to_cat_read(c: LoreCategory) -> LoreCategoryRead:
    defs: list[CustomFieldDefinition] = []
    try:
        raw = json.loads(c.field_definitions_json or "[]")
        if isinstance(raw, list):
            for d in raw:
                if isinstance(d, dict) and str(d.get("label", "")).strip():
                    key = str(d.get("key") or re.sub(r"[^a-z0-9_]+", "_", str(d["label"]).lower()).strip("_"))
                    defs.append(CustomFieldDefinition(key=key or "field", label=str(d["label"]), type=str(d.get("type", "text"))))
    except (ValueError, TypeError):
        pass
    return LoreCategoryRead(id=c.id, name=c.name, description=c.description, is_custom=c.is_custom, field_definitions=defs)


def list_categories(db: Session) -> list[LoreCategoryRead]:
    ensure_preset_categories(db)
    rows = list(db.scalars(select(LoreCategory).order_by(LoreCategory.is_custom.asc(), LoreCategory.name.asc())).all())
    return [_to_cat_read(r) for r in rows]


def create_category(db: Session, data: LoreCategoryCreate) -> LoreCategoryRead:
    ensure_preset_categories(db)
    if db.scalar(select(LoreCategory).where(func.lower(LoreCategory.name) == data.name.lower())):
        raise ValueError(f"Lore category '{data.name}' already exists.")
    row = LoreCategory(
        name=data.name, description=data.description.strip(), is_custom=True,
        field_definitions_json=json.dumps([d.model_dump() for d in data.field_definitions], ensure_ascii=False),
        created_at=utc_now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return _to_cat_read(row)


# ---------- FTS5 Search Index helpers ----------

def _details_to_text(details: dict[str, Any]) -> str:
    parts: list[str] = []
    for k, v in (details or {}).items():
        if v is not None and str(v).strip():
            parts.append(f"{k}: {v}")
    return " | ".join(parts)


def _sync_fts(db: Session, entry: LoreEntry) -> None:
    try:
        details = json.loads(entry.details_json or "{}")
    except (ValueError, TypeError):
        details = {}
    details_text = _details_to_text(details if isinstance(details, dict) else {})
    try:
        db.execute(text("DELETE FROM lore_fts WHERE lore_id = :lid"), {"lid": entry.id})
        db.execute(
            text(
                "INSERT INTO lore_fts (lore_id, name, category, short_summary, description, origin, history, tags, details_text, rule_scope) "
                "VALUES (:lid, :name, :category, :summary, :desc, :origin, :history, :tags, :details, :scope)"
            ),
            {
                "lid": entry.id, "name": entry.name, "category": entry.category,
                "summary": entry.short_summary, "desc": entry.description,
                "origin": entry.origin, "history": entry.history, "tags": entry.tags,
                "details": details_text, "scope": entry.rule_scope,
            },
        )
    except Exception:
        # Fallback silently if FTS5 table isn't present in a bare test DB
        pass


def _delete_fts(db: Session, lore_id: int) -> None:
    try:
        db.execute(text("DELETE FROM lore_fts WHERE lore_id = :lid"), {"lid": lore_id})
    except Exception:
        pass


def _fts_matching_ids(db: Session, query: str) -> list[int] | None:
    tokens = [re.sub(r'[^a-zA-Z0-9_]+', "", t) for t in query.strip().split()]
    tokens = [t for t in tokens if t]
    if not tokens:
        return None
    fts_expr = " AND ".join(f'"{t}"*' for t in tokens)
    try:
        rows = db.execute(
            text("SELECT lore_id FROM lore_fts WHERE lore_fts MATCH :expr"),
            {"expr": fts_expr},
        ).fetchall()
        return [int(r[0]) for r in rows]
    except Exception:
        return None


# ---------- Snapshot / Version History ----------

def _snapshot_entry(entry: LoreEntry) -> dict[str, Any]:
    try:
        details = json.loads(entry.details_json or "{}")
    except (ValueError, TypeError):
        details = {}
    return {
        "name": entry.name,
        "category": entry.category,
        "short_summary": entry.short_summary,
        "description": entry.description,
        "origin": entry.origin,
        "history": entry.history,
        "tags": entry.tags,
        "canon_status": entry.canon_status,
        "canon_change_reason": entry.canon_change_reason,
        "references_notes": entry.references_notes,
        "details": details,
        "rule_scope": entry.rule_scope,
        "rule_exceptions": entry.rule_exceptions,
        "rule_conflicts_note": entry.rule_conflicts_note,
    }


def _record_version(db: Session, entry: LoreEntry, reason: str = "") -> None:
    db.add(
        LoreVersion(
            lore_id=entry.id,
            version_number=entry.version_number,
            snapshot_json=json.dumps(_snapshot_entry(entry), ensure_ascii=False),
            change_reason=reason.strip(),
            created_at=utc_now(),
        )
    )


# ---------- Entity resolution ----------

def _resolve_entity(db: Session, entity_type: str, entity_id: int) -> tuple[str, str]:
    et = entity_type.strip().lower()
    if et == "character":
        obj = db.get(Character, entity_id)
        return (obj.full_name, f"Character · {obj.category}") if obj else (f"Character #{entity_id}", "Missing")
    if et == "location":
        obj = db.get(Location, entity_id)
        return (obj.name, obj.location_type) if obj else (f"Location #{entity_id}", "Missing")
    if et == "civilization":
        obj = db.get(Civilization, entity_id)
        return (obj.name, f"Civilization · {obj.status}") if obj else (f"Civilization #{entity_id}", "Missing")
    if et == "species":
        obj = db.get(Species, entity_id)
        return (obj.name, f"Species · {obj.status}") if obj else (f"Species #{entity_id}", "Missing")
    if et == "project":
        obj = db.get(Project, entity_id)
        return (obj.title, obj.project_type) if obj else (f"Project #{entity_id}", "Missing")
    if et == "series":
        obj = db.get(Series, entity_id)
        return (obj.name, "Series") if obj else (f"Series #{entity_id}", "Missing")
    if et == "universe":
        obj = db.get(Universe, entity_id)
        return (obj.name, "Universe") if obj else (f"Universe #{entity_id}", "Missing")
    return (f"{entity_type} #{entity_id}", entity_type)


# ---------- Lore CRUD ----------

def list_lore(
    db: Session,
    search: str | None = None,
    category: str | None = None,
    universe_id: int | None = None,
    canon_status: str | None = None,
    sort: str = "updated_desc",
    limit: int = 100,
    offset: int = 0,
) -> list[LoreSummaryRead]:
    stmt = select(LoreEntry).options(joinedload(LoreEntry.universe))
    if category and category.strip():
        stmt = stmt.where(func.lower(LoreEntry.category) == category.strip().lower())
    if universe_id is not None:
        stmt = stmt.where(LoreEntry.universe_id == universe_id)
    if canon_status and canon_status.strip():
        stmt = stmt.where(func.lower(LoreEntry.canon_status) == canon_status.strip().lower())

    if search and search.strip():
        q = search.strip()
        fts_ids = _fts_matching_ids(db, q)
        p = f"%{q}%"
        like_cond = or_(
            LoreEntry.name.ilike(p),
            LoreEntry.short_summary.ilike(p),
            LoreEntry.description.ilike(p),
            LoreEntry.category.ilike(p),
            LoreEntry.tags.ilike(p),
            LoreEntry.details_json.ilike(p),
        )
        if fts_ids:
            stmt = stmt.where(or_(LoreEntry.id.in_(fts_ids), like_cond))
        else:
            stmt = stmt.where(like_cond)

    sort_map = {
        "updated_desc": LoreEntry.updated_at.desc(),
        "name_asc": func.lower(LoreEntry.name).asc(),
        "name_desc": func.lower(LoreEntry.name).desc(),
        "created_desc": LoreEntry.created_at.desc(),
    }
    rows = list(db.scalars(stmt.order_by(sort_map.get(sort, LoreEntry.updated_at.desc()), LoreEntry.id.desc()).offset(offset).limit(limit)).all())
    ids = [r.id for r in rows]

    rel_cnt: dict[int, int] = {i: 0 for i in ids}
    ref_cnt: dict[int, int] = {i: 0 for i in ids}
    assoc_cnt: dict[int, int] = {i: 0 for i in ids}
    locs_by_lore: dict[int, list[str]] = {i: [] for i in ids}

    if ids:
        for sid, c in db.execute(select(LoreRelationship.source_lore_id, func.count()).where(LoreRelationship.source_lore_id.in_(ids)).group_by(LoreRelationship.source_lore_id)).all():
            rel_cnt[int(sid)] += int(c)
        for tid, c in db.execute(select(LoreRelationship.target_lore_id, func.count()).where(LoreRelationship.target_lore_id.in_(ids)).group_by(LoreRelationship.target_lore_id)).all():
            rel_cnt[int(tid)] += int(c)
        for lid, c in db.execute(select(LoreReference.lore_id, func.count()).where(LoreReference.lore_id.in_(ids)).group_by(LoreReference.lore_id)).all():
            ref_cnt[int(lid)] = int(c)
        for lid, c in db.execute(select(LoreEntityAssociation.lore_id, func.count()).where(LoreEntityAssociation.lore_id.in_(ids)).group_by(LoreEntityAssociation.lore_id)).all():
            assoc_cnt[int(lid)] = int(c)
        for lid, eid in db.execute(select(LoreEntityAssociation.lore_id, LoreEntityAssociation.entity_id).where(LoreEntityAssociation.lore_id.in_(ids), LoreEntityAssociation.entity_type == "location")).all():
            nm = db.scalar(select(Location.name).where(Location.id == eid))
            if nm:
                locs_by_lore[int(lid)].append(nm)

    return [
        LoreSummaryRead(
            id=r.id, universe_id=r.universe_id, universe_name=r.universe.name if r.universe else None,
            category=r.category, is_custom_category=r.is_custom_category, name=r.name,
            short_summary=r.short_summary, description=r.description, tags=r.tags,
            canon_status=r.canon_status, rule_scope=r.rule_scope, version_number=r.version_number,
            relationship_count=rel_cnt[r.id], reference_count=ref_cnt[r.id],
            association_count=assoc_cnt[r.id], associated_locations=locs_by_lore[r.id],
            updated_at=r.updated_at,
        )
        for r in rows
    ]


def get_lore_detail(db: Session, lore_id: int) -> LoreDetailRead | None:
    entry = db.scalar(
        select(LoreEntry)
        .options(
            joinedload(LoreEntry.universe),
            joinedload(LoreEntry.references),
            joinedload(LoreEntry.associations),
            joinedload(LoreEntry.artifact_history),
        )
        .where(LoreEntry.id == lore_id)
    )
    if entry is None:
        return None

    try:
        details = json.loads(entry.details_json or "{}")
    except (ValueError, TypeError):
        details = {}

    rels_out = list(db.scalars(select(LoreRelationship).where(LoreRelationship.source_lore_id == lore_id)).all())
    rels_in = list(db.scalars(select(LoreRelationship).where(LoreRelationship.target_lore_id == lore_id)).all())
    relationships: list[LoreRelationshipRead] = []
    for r in rels_out:
        other = db.get(LoreEntry, r.target_lore_id)
        if other:
            relationships.append(LoreRelationshipRead(
                id=r.id, direction="out", other_lore_id=other.id, other_lore_name=other.name,
                other_lore_category=other.category, other_lore_canon_status=other.canon_status,
                relation_type=r.relation_type, notes=r.notes,
            ))
    for r in rels_in:
        other = db.get(LoreEntry, r.source_lore_id)
        if other:
            relationships.append(LoreRelationshipRead(
                id=r.id, direction="in", other_lore_id=other.id, other_lore_name=other.name,
                other_lore_category=other.category, other_lore_canon_status=other.canon_status,
                relation_type=r.relation_type, notes=r.notes,
            ))

    associations: list[LoreAssociationRead] = []
    for a in sorted(entry.associations, key=lambda x: x.id):
        ename, esub = _resolve_entity(db, a.entity_type, a.entity_id)
        associations.append(LoreAssociationRead(
            id=a.id, entity_type=a.entity_type, entity_id=a.entity_id,
            entity_name=ename, entity_subtitle=esub, role_note=a.role_note,
        ))

    version_count = int(db.scalar(select(func.count(LoreVersion.id)).where(LoreVersion.lore_id == lore_id)) or 0)

    return LoreDetailRead(
        id=entry.id, universe_id=entry.universe_id,
        universe_name=entry.universe.name if entry.universe else None,
        category=entry.category, is_custom_category=entry.is_custom_category,
        name=entry.name, short_summary=entry.short_summary, description=entry.description,
        origin=entry.origin, history=entry.history, tags=entry.tags,
        canon_status=entry.canon_status, canon_change_reason=entry.canon_change_reason,
        references_notes=entry.references_notes, details=details if isinstance(details, dict) else {},
        rule_scope=entry.rule_scope, rule_exceptions=entry.rule_exceptions,
        rule_conflicts_note=entry.rule_conflicts_note, version_number=entry.version_number,
        relationships=relationships,
        references=[LoreReferenceRead.model_validate(rf) for rf in sorted(entry.references, key=lambda x: x.id)],
        associations=associations,
        artifact_history=[ArtifactHistoryRead.model_validate(ah) for ah in sorted(entry.artifact_history, key=lambda x: x.created_at, reverse=True)],
        version_count=version_count,
        created_at=entry.created_at, updated_at=entry.updated_at,
    )


def create_lore(db: Session, data: LoreCreate) -> LoreDetailRead:
    ensure_preset_categories(db)
    if data.universe_id is not None and db.get(Universe, data.universe_id) is None:
        raise LookupError("Selected universe does not exist.")
    cat_row = db.scalar(select(LoreCategory).where(func.lower(LoreCategory.name) == data.category.strip().lower()))
    is_custom = bool(cat_row.is_custom) if cat_row else True
    canon = data.canon_status.strip() or "Unconfirmed"
    if canon not in config.LORE_CANON_STATUSES:
        raise ValueError(f"Invalid canon status '{canon}'.")

    now = utc_now()
    entry = LoreEntry(
        universe_id=data.universe_id, category=data.category.strip(), is_custom_category=is_custom,
        name=data.name, short_summary=data.short_summary, description=data.description,
        origin=data.origin, history=data.history, tags=data.tags,
        canon_status=canon, canon_change_reason=data.canon_change_reason,
        references_notes=data.references_notes,
        details_json=json.dumps(data.details or {}, ensure_ascii=False),
        rule_scope=data.rule_scope, rule_exceptions=data.rule_exceptions,
        rule_conflicts_note=data.rule_conflicts_note,
        version_number=1, created_at=now, updated_at=now,
    )
    db.add(entry)
    db.flush()
    _record_version(db, entry, reason="Initial version created")
    _sync_fts(db, entry)
    db.commit()
    return get_lore_detail(db, entry.id)  # type: ignore[return-value]


def update_lore(db: Session, lore_id: int, data: LoreUpdate) -> LoreDetailRead | None:
    entry = db.get(LoreEntry, lore_id)
    if entry is None:
        return None
    if data.canon_status is not None and data.canon_status not in config.LORE_CANON_STATUSES:
        raise ValueError(f"Invalid canon status '{data.canon_status}'.")

    # Save previous version snapshot before applying significant edits
    _record_version(db, entry, reason=data.change_reason or data.canon_change_reason or "Updated lore record")

    if data.unassign_universe:
        entry.universe_id = None
    elif data.universe_id is not None:
        if db.get(Universe, data.universe_id) is None:
            raise LookupError("Selected universe does not exist.")
        entry.universe_id = data.universe_id

    for field in (
        "name", "category", "short_summary", "description", "origin", "history", "tags",
        "canon_status", "canon_change_reason", "references_notes",
        "rule_scope", "rule_exceptions", "rule_conflicts_note",
    ):
        val = getattr(data, field)
        if val is not None:
            setattr(entry, field, val)
    if data.details is not None:
        entry.details_json = json.dumps(data.details, ensure_ascii=False)

    entry.version_number = (entry.version_number or 1) + 1
    entry.updated_at = utc_now()
    _sync_fts(db, entry)
    db.commit()
    return get_lore_detail(db, lore_id)


def delete_lore(db: Session, lore_id: int) -> bool:
    entry = db.get(LoreEntry, lore_id)
    if entry is None:
        return False
    _delete_fts(db, lore_id)
    db.delete(entry)
    db.commit()
    return True


# ---------- Versions ----------

def list_versions(db: Session, lore_id: int) -> list[LoreVersionRead]:
    rows = list(db.scalars(select(LoreVersion).where(LoreVersion.lore_id == lore_id).order_by(LoreVersion.version_number.desc(), LoreVersion.id.desc())).all())
    out = []
    for r in rows:
        try:
            snap = json.loads(r.snapshot_json or "{}")
        except (ValueError, TypeError):
            snap = {}
        out.append(LoreVersionRead(id=r.id, version_number=r.version_number, snapshot=snap, change_reason=r.change_reason, created_at=r.created_at))
    return out


def restore_version(db: Session, lore_id: int, version_id: int) -> LoreDetailRead:
    entry = db.get(LoreEntry, lore_id)
    if entry is None:
        raise LookupError("Lore entry not found.")
    ver = db.scalar(select(LoreVersion).where(LoreVersion.id == version_id, LoreVersion.lore_id == lore_id))
    if ver is None:
        raise LookupError("Version snapshot not found.")
    snap = json.loads(ver.snapshot_json or "{}")

    # Preserve current state before restoring
    _record_version(db, entry, reason=f"Saved before restoring version #{ver.version_number}")

    for field in (
        "name", "category", "short_summary", "description", "origin", "history", "tags",
        "canon_status", "canon_change_reason", "references_notes",
        "rule_scope", "rule_exceptions", "rule_conflicts_note",
    ):
        if field in snap:
            setattr(entry, field, snap[field])
    if "details" in snap:
        entry.details_json = json.dumps(snap["details"] or {}, ensure_ascii=False)

    entry.version_number = (entry.version_number or 1) + 1
    entry.updated_at = utc_now()
    _sync_fts(db, entry)
    db.commit()
    return get_lore_detail(db, lore_id)  # type: ignore[return-value]


# ---------- Relationships, References, Associations, Artifact History ----------

def add_relationship(db: Session, lore_id: int, data: LoreRelationshipCreate) -> dict:
    if lore_id == data.target_lore_id:
        raise ValueError("A lore entry cannot reference itself.")
    if db.get(LoreEntry, lore_id) is None or db.get(LoreEntry, data.target_lore_id) is None:
        raise LookupError("Lore entry not found.")
    existing = db.scalar(select(LoreRelationship).where(
        LoreRelationship.source_lore_id == lore_id,
        LoreRelationship.target_lore_id == data.target_lore_id,
        LoreRelationship.relation_type == data.relation_type.strip(),
    ))
    if existing:
        raise ValueError("This relationship already exists.")
    row = LoreRelationship(source_lore_id=lore_id, target_lore_id=data.target_lore_id, relation_type=data.relation_type.strip(), notes=data.notes.strip(), created_at=utc_now())
    db.add(row)
    db.commit()
    return {"id": row.id, "message": "Relationship added."}


def delete_relationship(db: Session, rel_id: int) -> bool:
    row = db.get(LoreRelationship, rel_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def add_reference(db: Session, lore_id: int, data: LoreReferenceCreate) -> LoreReferenceRead:
    if db.get(LoreEntry, lore_id) is None:
        raise LookupError("Lore entry not found.")
    row = LoreReference(
        lore_id=lore_id, source_type=data.source_type, source_record_id=data.source_record_id,
        reference_label=data.reference_label.strip(), excerpt_notes=data.excerpt_notes.strip(),
        canon_status=data.canon_status, created_at=utc_now(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return LoreReferenceRead.model_validate(row)


def delete_reference(db: Session, ref_id: int) -> bool:
    row = db.get(LoreReference, ref_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def add_association(db: Session, lore_id: int, data: LoreAssociationCreate) -> LoreAssociationRead:
    if db.get(LoreEntry, lore_id) is None:
        raise LookupError("Lore entry not found.")
    et = data.entity_type.strip().lower()
    existing = db.scalar(select(LoreEntityAssociation).where(
        LoreEntityAssociation.lore_id == lore_id,
        LoreEntityAssociation.entity_type == et,
        LoreEntityAssociation.entity_id == data.entity_id,
    ))
    if existing:
        raise ValueError("This association already exists.")
    row = LoreEntityAssociation(lore_id=lore_id, entity_type=et, entity_id=data.entity_id, role_note=data.role_note.strip(), created_at=utc_now())
    db.add(row)
    db.commit()
    ename, esub = _resolve_entity(db, et, data.entity_id)
    return LoreAssociationRead(id=row.id, entity_type=et, entity_id=data.entity_id, entity_name=ename, entity_subtitle=esub, role_note=row.role_note)


def delete_association(db: Session, assoc_id: int) -> bool:
    row = db.get(LoreEntityAssociation, assoc_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True


def add_artifact_history(db: Session, lore_id: int, data: ArtifactHistoryCreate) -> ArtifactHistoryRead:
    if db.get(LoreEntry, lore_id) is None:
        raise LookupError("Lore entry not found.")
    row = ArtifactHistoryEvent(lore_id=lore_id, created_at=utc_now(), **data.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return ArtifactHistoryRead.model_validate(row)


def delete_artifact_history(db: Session, event_id: int) -> bool:
    row = db.get(ArtifactHistoryEvent, event_id)
    if not row:
        return False
    db.delete(row)
    db.commit()
    return True
