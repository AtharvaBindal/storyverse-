"""Service layer for Storyverse V0.6: Relationships, Family Trees & Bloodlines.

Key guarantees:
- Directed & mutual relationships stored once without duplicate reciprocal rows.
- Reverse labels resolved dynamically when viewing from the target character.
- Circular ancestry prevented across biological/ancestry Parent↔Child and
  Grandparent↔Grandchild links using graph reachability.
- Circular bloodline branch nesting prevented.
- Extinct/resurrected/transcended bloodlines stay permanently in SQLite with full event logs.
- Inherited traits are NEVER auto-assigned to descendants; character expression
  records are always explicit.
"""

from __future__ import annotations

import json
from collections import deque
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

import app.config as config
from app.models.character import Character
from app.models.lore import LoreEntry
from app.models.project import Project
from app.models.relationship import (
    Bloodline,
    BloodlineBranch,
    BloodlineHistoricalEvent,
    BloodlineMembership,
    BloodlineTrait,
    CharacterRelationship,
    CharacterTraitExpression,
    InheritedTrait,
    RelationshipHistory,
    RelationshipType,
)
from app.models.universe import Universe
from app.models.world import Civilization, Location, Species
from app.schemas.relationship import (
    BloodlineBranchCreate,
    BloodlineBranchRead,
    BloodlineBranchUpdate,
    BloodlineCreate,
    BloodlineDetailRead,
    BloodlineEventCreate,
    BloodlineEventRead,
    BloodlineLineageResponse,
    BloodlineMembershipCreate,
    BloodlineMembershipRead,
    BloodlineSummaryRead,
    BloodlineTraitLinkCreate,
    BloodlineTraitLinkRead,
    BloodlineUpdate,
    CharacterConnectionItem,
    CharacterConnectionsSummary,
    CharacterMini,
    CharacterTraitExpressionCreate,
    CharacterTraitExpressionRead,
    FamilyTreeNode,
    FamilyTreeResponse,
    InheritedTraitCreate,
    InheritedTraitRead,
    InheritedTraitUpdate,
    RelationshipCreate,
    RelationshipDetailRead,
    RelationshipHistoryCreate,
    RelationshipHistoryRead,
    RelationshipRead,
    RelationshipSearchResult,
    RelationshipTypeCreate,
    RelationshipTypeRead,
    RelationshipUpdate,
)
from app.utils.time_utils import utc_now

PARENT_TYPES = {"parent", "adoptive parent", "guardian"}
CHILD_TYPES = {"child", "adopted child", "ward"}
GRANDPARENT_TYPES = {"grandparent"}
GRANDCHILD_TYPES = {"grandchild"}
SIBLING_TYPES = {"sibling", "half-sibling", "step-sibling"}
SPOUSE_TYPES = {"spouse", "former spouse", "romantic partner", "fiancé", "fiance"}


def _char_mini(c: Character) -> CharacterMini:
    return CharacterMini(
        id=c.id,
        full_name=c.full_name,
        category=c.category,
        status=c.status,
        species=c.species,
        universe_id=c.universe_id,
        profile_image_path=c.profile_image_path,
    )


def _get_char_or_raise(db: Session, cid: int, label: str = "Character") -> Character:
    c = db.get(Character, cid)
    if c is None:
        raise ValueError(f"{label} (#{cid}) not found.")
    return c


def seed_relationship_types(db: Session) -> None:
    existing = {
        nm.lower() for nm in db.scalars(select(RelationshipType.name)).all()
    }
    now = utc_now()
    added = False
    for name, rev, cat, bidir, anc in config.PRESET_RELATIONSHIP_TYPES:
        if name.lower() not in existing:
            db.add(
                RelationshipType(
                    name=name,
                    reverse_name=rev,
                    category=cat,
                    is_bidirectional=bidir,
                    is_ancestry=anc,
                    is_custom=False,
                    created_at=now,
                )
            )
            added = True
    if added:
        db.commit()


def list_relationship_types(db: Session) -> list[RelationshipTypeRead]:
    seed_relationship_types(db)
    rows = db.scalars(
        select(RelationshipType).order_by(RelationshipType.is_custom.asc(), RelationshipType.category.asc(), RelationshipType.name.asc())
    ).all()
    return [RelationshipTypeRead.model_validate(r) for r in rows]


def create_relationship_type(db: Session, data: RelationshipTypeCreate) -> RelationshipTypeRead:
    seed_relationship_types(db)
    nm = data.name.strip()
    if db.scalar(select(RelationshipType).where(func.lower(RelationshipType.name) == nm.lower())):
        raise ValueError(f"Relationship type '{nm}' already exists.")
    rt = RelationshipType(
        name=nm,
        reverse_name=data.reverse_name.strip() or nm,
        category=data.category.strip() or "Custom",
        is_bidirectional=data.is_bidirectional,
        is_ancestry=data.is_ancestry,
        is_custom=True,
        created_at=utc_now(),
    )
    db.add(rt)
    db.commit()
    db.refresh(rt)
    return RelationshipTypeRead.model_validate(rt)


def _lookup_type(db: Session, name: str) -> RelationshipType | None:
    seed_relationship_types(db)
    return db.scalar(select(RelationshipType).where(func.lower(RelationshipType.name) == name.strip().lower()))


def _ancestry_edge_for_rel(r_type: str, is_ancestry: bool, src_id: int, tgt_id: int, lineage_kind: str) -> tuple[int, int] | None:
    """Return canonical (ancestor_id, descendant_id) edge for cycle checks.

    Step-parent and guardian relationships are not biological ancestry cycles,
    so only biological/unknown/disputed/default ancestry edges are guarded.
    """
    t = r_type.strip().lower()
    if lineage_kind.strip().lower() in {"step", "guardian", "adoptive"}:
        return None
    if t in {"parent", "grandparent"} or (is_ancestry and t not in {"child", "grandchild"}):
        return (src_id, tgt_id)
    if t in {"child", "grandchild"}:
        return (tgt_id, src_id)
    return None


def _would_create_ancestry_cycle(
    db: Session,
    ancestor_id: int,
    descendant_id: int,
    exclude_rel_id: int | None = None,
) -> bool:
    if ancestor_id == descendant_id:
        return True
    # Build adjacency map ancestor -> set of descendants from existing relationships
    graph: dict[int, set[int]] = {}
    q = select(CharacterRelationship)
    if exclude_rel_id is not None:
        q = q.where(CharacterRelationship.id != exclude_rel_id)
    for r in db.scalars(q).all():
        edge = _ancestry_edge_for_rel(r.relationship_type, r.is_ancestry, r.source_character_id, r.target_character_id, r.lineage_kind)
        if edge:
            graph.setdefault(edge[0], set()).add(edge[1])

    # If ancestor_id is already reachable from descendant_id, adding ancestor->descendant forms a cycle
    visited: set[int] = set()
    queue: deque[int] = deque([descendant_id])
    while queue:
        cur = queue.popleft()
        if cur == ancestor_id:
            return True
        if cur in visited:
            continue
        visited.add(cur)
        for nxt in graph.get(cur, ()):
            if nxt not in visited:
                queue.append(nxt)
    return False


def _rel_to_read(db: Session, r: CharacterRelationship) -> RelationshipRead:
    src = db.get(Character, r.source_character_id)
    tgt = db.get(Character, r.target_character_id)
    uni = db.get(Universe, r.universe_id) if r.universe_id else None
    fl = db.get(LoreEntry, r.faction_lore_id) if r.faction_lore_id else None
    hcnt = int(db.scalar(select(func.count(RelationshipHistory.id)).where(RelationshipHistory.relationship_id == r.id)) or 0)
    return RelationshipRead(
        id=r.id,
        universe_id=r.universe_id,
        universe_name=uni.name if uni else None,
        source_character_id=r.source_character_id,
        target_character_id=r.target_character_id,
        source_character=_char_mini(src) if src else CharacterMini(id=r.source_character_id, full_name="(Deleted)"),
        target_character=_char_mini(tgt) if tgt else CharacterMini(id=r.target_character_id, full_name="(Deleted)"),
        relationship_type=r.relationship_type,
        reverse_label=r.reverse_label or r.relationship_type,
        category=r.category,
        is_mutual=r.is_mutual,
        is_ancestry=r.is_ancestry,
        lineage_kind=r.lineage_kind,
        status=r.status,
        importance=r.importance,
        description=r.description,
        start_ref=r.start_ref,
        end_ref=r.end_ref,
        faction_lore_id=r.faction_lore_id,
        faction_lore_name=fl.name if fl else None,
        canon_status=r.canon_status,
        notes=r.notes,
        history_count=hcnt,
        created_at=r.created_at,
        updated_at=r.updated_at,
    )


def _history_to_read(db: Session, h: RelationshipHistory) -> RelationshipHistoryRead:
    proj = db.get(Project, h.project_id) if h.project_id else None
    return RelationshipHistoryRead(
        id=h.id,
        relationship_id=h.relationship_id,
        title=h.title,
        description=h.description,
        state_before=h.state_before,
        state_after=h.state_after,
        project_id=h.project_id,
        project_title=proj.title if proj else None,
        timeline_reference=h.timeline_reference,
        created_at=h.created_at,
    )


def list_relationships(
    db: Session,
    search: str = "",
    universe_id: int | None = None,
    character_id: int | None = None,
    category: str = "",
    relationship_type: str = "",
    status: str = "",
    sort: str = "updated_desc",
    limit: int = 120,
    offset: int = 0,
) -> dict[str, Any]:
    stmt = select(CharacterRelationship)
    if universe_id is not None:
        stmt = stmt.where(CharacterRelationship.universe_id == universe_id)
    if character_id is not None:
        stmt = stmt.where(
            or_(
                CharacterRelationship.source_character_id == character_id,
                CharacterRelationship.target_character_id == character_id,
            )
        )
    if category:
        stmt = stmt.where(func.lower(CharacterRelationship.category) == category.strip().lower())
    if relationship_type:
        stmt = stmt.where(func.lower(CharacterRelationship.relationship_type) == relationship_type.strip().lower())
    if status:
        stmt = stmt.where(func.lower(CharacterRelationship.status) == status.strip().lower())

    rows = list(db.scalars(stmt).all())
    reads = [_rel_to_read(db, r) for r in rows]

    if search.strip():
        q = search.strip().lower()
        reads = [
            item for item in reads
            if q in item.source_character.full_name.lower()
            or q in item.target_character.full_name.lower()
            or q in item.relationship_type.lower()
            or q in item.reverse_label.lower()
            or q in item.description.lower()
            or q in item.category.lower()
            or q in item.notes.lower()
        ]

    if sort == "type_asc":
        reads.sort(key=lambda x: (x.relationship_type.lower(), x.source_character.full_name.lower()))
    elif sort == "status_asc":
        reads.sort(key=lambda x: (x.status.lower(), x.source_character.full_name.lower()))
    elif sort == "name_asc":
        reads.sort(key=lambda x: (x.source_character.full_name.lower(), x.target_character.full_name.lower()))
    else:
        reads.sort(key=lambda x: x.updated_at, reverse=True)

    total = len(reads)
    return {"total": total, "items": reads[offset : offset + limit]}


def get_relationship(db: Session, rel_id: int) -> RelationshipDetailRead | None:
    r = db.get(CharacterRelationship, rel_id)
    if r is None:
        return None
    base = _rel_to_read(db, r)
    hist = [
        _history_to_read(db, h)
        for h in db.scalars(
            select(RelationshipHistory)
            .where(RelationshipHistory.relationship_id == r.id)
            .order_by(RelationshipHistory.created_at.desc(), RelationshipHistory.id.desc())
        ).all()
    ]
    return RelationshipDetailRead(**base.model_dump(), history=hist)


def create_relationship(db: Session, data: RelationshipCreate) -> RelationshipDetailRead:
    if data.source_character_id == data.target_character_id:
        raise ValueError("A character cannot have a relationship with themselves.")
    src = _get_char_or_raise(db, data.source_character_id, "Source character")
    tgt = _get_char_or_raise(db, data.target_character_id, "Target character")

    rtype_name = data.relationship_type.strip()
    meta = _lookup_type(db, rtype_name)
    rev_label = (data.reverse_label.strip() or (meta.reverse_name if meta else rtype_name))
    category = (data.category.strip() or (meta.category if meta else "Custom"))
    is_mutual = data.is_mutual if data.is_mutual is not None else (meta.is_bidirectional if meta else False)
    is_ancestry = data.is_ancestry if data.is_ancestry is not None else (meta.is_ancestry if meta else False)
    if rtype_name.lower() in {"parent", "grandparent", "child", "grandchild"}:
        is_ancestry = True

    # Prevent exact duplicate
    dup_same = db.scalar(
        select(CharacterRelationship).where(
            CharacterRelationship.source_character_id == src.id,
            CharacterRelationship.target_character_id == tgt.id,
            func.lower(CharacterRelationship.relationship_type) == rtype_name.lower(),
        )
    )
    if dup_same:
        raise ValueError(f"Relationship '{src.full_name} → {rtype_name} → {tgt.full_name}' already exists.")

    # Prevent duplicate reciprocal entry when mutual or exact reverse pair already recorded
    dup_rev = db.scalar(
        select(CharacterRelationship).where(
            CharacterRelationship.source_character_id == tgt.id,
            CharacterRelationship.target_character_id == src.id,
            or_(
                func.lower(CharacterRelationship.relationship_type) == rev_label.lower(),
                (
                    func.lower(CharacterRelationship.relationship_type) == rtype_name.lower()
                    if is_mutual else False
                ),
            ),
        )
    )
    if dup_rev:
        raise ValueError(
            f"Reciprocal relationship already exists between '{tgt.full_name}' and '{src.full_name}' "
            f"(#{dup_rev.id}: {dup_rev.relationship_type} / {dup_rev.reverse_label})."
        )

    # Circular ancestry check
    edge = _ancestry_edge_for_rel(rtype_name, is_ancestry, src.id, tgt.id, data.lineage_kind)
    if edge and _would_create_ancestry_cycle(db, edge[0], edge[1]):
        raise ValueError(
            f"Cannot create '{rtype_name}' relationship: it would create a circular ancestry loop."
        )

    now = utc_now()
    rel = CharacterRelationship(
        universe_id=src.universe_id or tgt.universe_id,
        source_character_id=src.id,
        target_character_id=tgt.id,
        relationship_type=rtype_name,
        reverse_label=rev_label,
        category=category,
        is_mutual=is_mutual,
        is_ancestry=is_ancestry,
        lineage_kind=data.lineage_kind.strip(),
        status=data.status.strip() or "Active",
        importance=data.importance.strip() or "Secondary",
        description=data.description.strip(),
        start_ref=data.start_ref.strip(),
        end_ref=data.end_ref.strip(),
        faction_lore_id=data.faction_lore_id,
        canon_status=data.canon_status.strip() or "Confirmed Canon",
        notes=data.notes.strip(),
        created_at=now,
        updated_at=now,
    )
    db.add(rel)
    db.commit()
    return get_relationship(db, rel.id)  # type: ignore[return-value]


def update_relationship(db: Session, rel_id: int, data: RelationshipUpdate) -> RelationshipDetailRead | None:
    rel = db.get(CharacterRelationship, rel_id)
    if rel is None:
        return None
    updates = data.model_dump(exclude_unset=True)
    new_type = updates.get("relationship_type", rel.relationship_type)
    new_lineage = updates.get("lineage_kind", rel.lineage_kind)
    edge = _ancestry_edge_for_rel(new_type, rel.is_ancestry, rel.source_character_id, rel.target_character_id, new_lineage)
    if edge and _would_create_ancestry_cycle(db, edge[0], edge[1], exclude_rel_id=rel.id):
        raise ValueError("Updating this relationship would create a circular ancestry loop.")

    for key, val in updates.items():
        if isinstance(val, str):
            val = val.strip()
        setattr(rel, key, val)
    rel.updated_at = utc_now()
    db.commit()
    return get_relationship(db, rel.id)


def delete_relationship(db: Session, rel_id: int) -> bool:
    rel = db.get(CharacterRelationship, rel_id)
    if rel is None:
        return False
    db.delete(rel)
    db.commit()
    return True


def add_relationship_history(db: Session, rel_id: int, data: RelationshipHistoryCreate) -> RelationshipHistoryRead:
    rel = db.get(CharacterRelationship, rel_id)
    if rel is None:
        raise ValueError("Relationship not found.")
    now = utc_now()
    entry = RelationshipHistory(
        relationship_id=rel.id,
        title=data.title.strip(),
        description=data.description.strip(),
        state_before=data.state_before.strip(),
        state_after=data.state_after.strip(),
        project_id=data.project_id,
        timeline_reference=data.timeline_reference.strip(),
        created_at=now,
    )
    rel.updated_at = now
    db.add(entry)
    db.commit()
    db.refresh(entry)
    return _history_to_read(db, entry)


def delete_relationship_history(db: Session, history_id: int) -> bool:
    h = db.get(RelationshipHistory, history_id)
    if h is None:
        return False
    db.delete(h)
    db.commit()
    return True


def _connections_for_character(db: Session, char_id: int) -> list[CharacterConnectionItem]:
    rows = list(
        db.scalars(
            select(CharacterRelationship).where(
                or_(
                    CharacterRelationship.source_character_id == char_id,
                    CharacterRelationship.target_character_id == char_id,
                )
            ).order_by(CharacterRelationship.updated_at.desc())
        ).all()
    )
    items: list[CharacterConnectionItem] = []
    for r in rows:
        if r.source_character_id == char_id:
            other = db.get(Character, r.target_character_id)
            label = r.relationship_type
            direction = "mutual" if r.is_mutual else "outgoing"
        else:
            other = db.get(Character, r.source_character_id)
            label = r.reverse_label or r.relationship_type
            direction = "mutual" if r.is_mutual else "incoming"
        if not other:
            continue
        items.append(
            CharacterConnectionItem(
                relationship_id=r.id,
                other_character=_char_mini(other),
                display_label=label,
                direction=direction,
                category=r.category,
                lineage_kind=r.lineage_kind,
                status=r.status,
                importance=r.importance,
                description=r.description,
                start_ref=r.start_ref,
                end_ref=r.end_ref,
                canon_status=r.canon_status,
            )
        )
    return items


def get_character_connections_summary(db: Session, char_id: int) -> CharacterConnectionsSummary | None:
    ch = db.get(Character, char_id)
    if ch is None:
        return None
    conns = _connections_for_character(db, char_id)
    buckets: dict[str, list[CharacterConnectionItem]] = {
        "family": [], "social": [], "romantic": [], "political": [], "custom": []
    }
    for item in conns:
        cat_key = item.category.lower()
        if cat_key not in buckets:
            cat_key = "custom"
        buckets[cat_key].append(item)

    memberships = []
    for m in db.scalars(select(BloodlineMembership).where(BloodlineMembership.character_id == char_id)).all():
        bl = db.get(Bloodline, m.bloodline_id)
        br = db.get(BloodlineBranch, m.branch_id) if m.branch_id else None
        if bl:
            memberships.append({
                "membership_id": m.id,
                "bloodline_id": bl.id,
                "bloodline_name": bl.name,
                "bloodline_status": bl.status,
                "branch_id": br.id if br else None,
                "branch_name": br.name if br else None,
                "lineage_type": m.lineage_type,
                "generation_label": m.generation_label,
                "is_confirmed": m.is_confirmed,
            })

    exprs = list_character_trait_expressions(db, char_id)
    return CharacterConnectionsSummary(
        character_id=ch.id,
        character_name=ch.full_name,
        total_relationships=len(conns),
        family=buckets["family"],
        social=buckets["social"],
        romantic=buckets["romantic"],
        political=buckets["political"],
        custom=buckets["custom"],
        bloodlines=memberships,
        trait_expressions=exprs,
    )


def get_family_tree(db: Session, char_id: int, max_generations: int = 3) -> FamilyTreeResponse | None:
    root_char = db.get(Character, char_id)
    if root_char is None:
        return None

    # Build direct family maps across ALL characters so we can trace generations & shared parents
    all_rels = list(db.scalars(select(CharacterRelationship)).all())
    parents_of: dict[int, list[tuple[int, CharacterRelationship, str]]] = {}
    children_of: dict[int, list[tuple[int, CharacterRelationship, str]]] = {}
    for r in all_rels:
        t = r.relationship_type.strip().lower()
        if t in PARENT_TYPES:
            # source is parent of target
            parents_of.setdefault(r.target_character_id, []).append((r.source_character_id, r, r.relationship_type))
            children_of.setdefault(r.source_character_id, []).append((r.target_character_id, r, r.reverse_label or "Child"))
        elif t in CHILD_TYPES:
            # source is child of target
            parents_of.setdefault(r.source_character_id, []).append((r.target_character_id, r, r.reverse_label or "Parent"))
            children_of.setdefault(r.target_character_id, []).append((r.source_character_id, r, r.relationship_type))

    char_cache: dict[int, Character] = {}

    def _get_c(cid: int) -> Character | None:
        if cid not in char_cache:
            c = db.get(Character, cid)
            if c:
                char_cache[cid] = c
        return char_cache.get(cid)

    def _build_ancestors(cid: int, depth: int, seen: set[int]) -> list[FamilyTreeNode]:
        if depth <= 0:
            return []
        nodes: list[FamilyTreeNode] = []
        for pid, rel, lbl in parents_of.get(cid, []):
            if pid in seen:
                continue
            pc = _get_c(pid)
            if not pc:
                continue
            nodes.append(
                FamilyTreeNode(
                    character=_char_mini(pc),
                    relationship_id=rel.id,
                    relation_label=lbl,
                    lineage_kind=rel.lineage_kind,
                    status=rel.status,
                    children=_build_ancestors(pid, depth - 1, seen | {pid}),
                )
            )
        return nodes

    def _build_descendants(cid: int, depth: int, seen: set[int]) -> list[FamilyTreeNode]:
        if depth <= 0:
            return []
        nodes: list[FamilyTreeNode] = []
        for child_id, rel, lbl in children_of.get(cid, []):
            if child_id in seen:
                continue
            cc = _get_c(child_id)
            if not cc:
                continue
            nodes.append(
                FamilyTreeNode(
                    character=_char_mini(cc),
                    relationship_id=rel.id,
                    relation_label=lbl,
                    lineage_kind=rel.lineage_kind,
                    status=rel.status,
                    children=_build_descendants(child_id, depth - 1, seen | {child_id}),
                )
            )
        return nodes

    ancestors = _build_ancestors(char_id, max(1, min(max_generations, 6)), {char_id})
    descendants = _build_descendants(char_id, max(1, min(max_generations, 6)), {char_id})

    direct_parents = [
        FamilyTreeNode(character=n.character, relationship_id=n.relationship_id, relation_label=n.relation_label, lineage_kind=n.lineage_kind, status=n.status)
        for n in ancestors
    ]
    direct_children = [
        FamilyTreeNode(character=n.character, relationship_id=n.relationship_id, relation_label=n.relation_label, lineage_kind=n.lineage_kind, status=n.status)
        for n in descendants
    ]

    # Grandparents & grandchildren (from tree + explicit links)
    grandparents: list[FamilyTreeNode] = []
    gp_ids: set[int] = set()
    for pnode in ancestors:
        for gpnode in pnode.children:
            if gpnode.character.id not in gp_ids:
                gp_ids.add(gpnode.character.id)
                grandparents.append(FamilyTreeNode(character=gpnode.character, relationship_id=gpnode.relationship_id, relation_label="Grandparent", lineage_kind=gpnode.lineage_kind, status=gpnode.status))

    grandchildren: list[FamilyTreeNode] = []
    gc_ids: set[int] = set()
    for cnode in descendants:
        for gcnode in cnode.children:
            if gcnode.character.id not in gc_ids:
                gc_ids.add(gcnode.character.id)
                grandchildren.append(FamilyTreeNode(character=gcnode.character, relationship_id=gcnode.relationship_id, relation_label="Grandchild", lineage_kind=gcnode.lineage_kind, status=gcnode.status))

    conns = _connections_for_character(db, char_id)
    siblings: list[FamilyTreeNode] = []
    sibling_ids: set[int] = set()
    spouses: list[FamilyTreeNode] = []
    other_family: list[CharacterConnectionItem] = []

    for item in conns:
        lbl = item.display_label.strip().lower()
        if lbl in SIBLING_TYPES and item.other_character.id not in sibling_ids:
            sibling_ids.add(item.other_character.id)
            siblings.append(FamilyTreeNode(character=item.other_character, relationship_id=item.relationship_id, relation_label=item.display_label, lineage_kind=item.lineage_kind, status=item.status))
        elif lbl in SPOUSE_TYPES:
            spouses.append(FamilyTreeNode(character=item.other_character, relationship_id=item.relationship_id, relation_label=item.display_label, lineage_kind=item.lineage_kind, status=item.status))
        elif lbl in GRANDPARENT_TYPES and item.other_character.id not in gp_ids:
            gp_ids.add(item.other_character.id)
            grandparents.append(FamilyTreeNode(character=item.other_character, relationship_id=item.relationship_id, relation_label=item.display_label, lineage_kind=item.lineage_kind, status=item.status))
        elif lbl in GRANDCHILD_TYPES and item.other_character.id not in gc_ids:
            gc_ids.add(item.other_character.id)
            grandchildren.append(FamilyTreeNode(character=item.other_character, relationship_id=item.relationship_id, relation_label=item.display_label, lineage_kind=item.lineage_kind, status=item.status))
        elif item.category.lower() == "family" and lbl not in PARENT_TYPES and lbl not in CHILD_TYPES:
            other_family.append(item)

    # Infer siblings / half-siblings only when characters explicitly share recorded parent IDs
    my_parent_ids = {pid for pid, rel, _ in parents_of.get(char_id, []) if rel.lineage_kind.lower() != "guardian"}
    if my_parent_ids:
        candidate_shared: dict[int, int] = {}
        for pid in my_parent_ids:
            for child_id, rel, _ in children_of.get(pid, []):
                if child_id == char_id or rel.lineage_kind.lower() == "guardian":
                    continue
                candidate_shared[child_id] = candidate_shared.get(child_id, 0) + 1
        for sid, shared_cnt in candidate_shared.items():
            if sid in sibling_ids:
                continue
            sc = _get_c(sid)
            if not sc:
                continue
            inferred_lbl = "Sibling (Shared Parents)" if shared_cnt >= 2 else "Half-Sibling (Shared Parent)"
            siblings.append(FamilyTreeNode(character=_char_mini(sc), relation_label=inferred_lbl, is_inferred_sibling=True))

    return FamilyTreeResponse(
        root=_char_mini(root_char),
        parents=direct_parents,
        children=direct_children,
        siblings=siblings,
        spouses=spouses,
        grandparents=grandparents,
        grandchildren=grandchildren,
        ancestors=ancestors,
        descendants=descendants,
        other_family=other_family,
    )


# ==================== BLOODLINES, BRANCHES & MEMBERSHIPS ====================


def _bloodline_summary(db: Session, bl: Bloodline) -> BloodlineSummaryRead:
    uni = db.get(Universe, bl.universe_id) if bl.universe_id else None
    founder = db.get(Character, bl.founding_ancestor_id) if bl.founding_ancestor_id else None
    loc = db.get(Location, bl.primary_location_id) if bl.primary_location_id else None
    civ = db.get(Civilization, bl.civilization_id) if bl.civilization_id else None
    sp = db.get(Species, bl.species_id) if bl.species_id else None
    b_cnt = int(db.scalar(select(func.count(BloodlineBranch.id)).where(BloodlineBranch.bloodline_id == bl.id)) or 0)
    m_cnt = int(db.scalar(select(func.count(BloodlineMembership.id)).where(BloodlineMembership.bloodline_id == bl.id)) or 0)
    t_cnt = int(db.scalar(select(func.count(BloodlineTrait.id)).where(BloodlineTrait.bloodline_id == bl.id)) or 0)
    e_cnt = int(db.scalar(select(func.count(BloodlineHistoricalEvent.id)).where(BloodlineHistoricalEvent.bloodline_id == bl.id)) or 0)
    return BloodlineSummaryRead(
        id=bl.id,
        universe_id=bl.universe_id,
        universe_name=uni.name if uni else None,
        name=bl.name,
        alt_names=bl.alt_names,
        description=bl.description,
        origin=bl.origin,
        founding_ancestor_id=bl.founding_ancestor_id,
        founding_ancestor_name=founder.full_name if founder else None,
        primary_location_id=bl.primary_location_id,
        primary_location_name=loc.name if loc else None,
        civilization_id=bl.civilization_id,
        civilization_name=civ.name if civ else None,
        species_id=bl.species_id,
        species_name=sp.name if sp else None,
        status=bl.status,
        canon_status=bl.canon_status,
        tags=bl.tags,
        branch_count=b_cnt,
        member_count=m_cnt,
        trait_count=t_cnt,
        event_count=e_cnt,
        created_at=bl.created_at,
        updated_at=bl.updated_at,
    )


def _branch_to_read(db: Session, br: BloodlineBranch) -> BloodlineBranchRead:
    pbr = db.get(BloodlineBranch, br.parent_branch_id) if br.parent_branch_id else None
    fc = db.get(Character, br.founding_character_id) if br.founding_character_id else None
    loc = db.get(Location, br.primary_location_id) if br.primary_location_id else None
    mc = int(db.scalar(select(func.count(BloodlineMembership.id)).where(BloodlineMembership.branch_id == br.id)) or 0)
    return BloodlineBranchRead(
        id=br.id,
        bloodline_id=br.bloodline_id,
        parent_branch_id=br.parent_branch_id,
        parent_branch_name=pbr.name if pbr else None,
        founding_character_id=br.founding_character_id,
        founding_character_name=fc.full_name if fc else None,
        primary_location_id=br.primary_location_id,
        primary_location_name=loc.name if loc else None,
        name=br.name,
        origin=br.origin,
        description=br.description,
        historical_background=br.historical_background,
        distinguishing_traits=br.distinguishing_traits,
        status=br.status,
        notes=br.notes,
        member_count=mc,
        created_at=br.created_at,
        updated_at=br.updated_at,
    )


def _trait_to_read(db: Session, tr: InheritedTrait) -> InheritedTraitRead:
    uni = db.get(Universe, tr.universe_id) if tr.universe_id else None
    lore = db.get(LoreEntry, tr.linked_lore_id) if tr.linked_lore_id else None
    bl_cnt = int(db.scalar(select(func.count(BloodlineTrait.id)).where(BloodlineTrait.trait_id == tr.id)) or 0)
    ex_cnt = int(db.scalar(select(func.count(CharacterTraitExpression.id)).where(CharacterTraitExpression.trait_id == tr.id)) or 0)
    return InheritedTraitRead(
        id=tr.id,
        universe_id=tr.universe_id,
        universe_name=uni.name if uni else None,
        name=tr.name,
        category=tr.category,
        description=tr.description,
        origin=tr.origin,
        inheritance_conditions=tr.inheritance_conditions,
        known_exceptions=tr.known_exceptions,
        linked_lore_id=tr.linked_lore_id,
        linked_lore_name=lore.name if lore else None,
        canon_status=tr.canon_status,
        notes=tr.notes,
        bloodline_count=bl_cnt,
        expression_count=ex_cnt,
        created_at=tr.created_at,
        updated_at=tr.updated_at,
    )


def _event_to_read(db: Session, ev: BloodlineHistoricalEvent) -> BloodlineEventRead:
    br = db.get(BloodlineBranch, ev.branch_id) if ev.branch_id else None
    loc = db.get(Location, ev.location_id) if ev.location_id else None
    cids = json.loads(ev.relevant_character_ids_json or "[]")
    chars = []
    for cid in cids:
        c = db.get(Character, int(cid)) if str(cid).isdigit() else None
        if c:
            chars.append(_char_mini(c))
    lrefs = json.loads(ev.lore_refs_json or "[]")
    return BloodlineEventRead(
        id=ev.id,
        bloodline_id=ev.bloodline_id,
        branch_id=ev.branch_id,
        branch_name=br.name if br else None,
        event_type=ev.event_type,
        name=ev.name,
        description=ev.description,
        location_id=ev.location_id,
        location_name=loc.name if loc else None,
        timeline_reference=ev.timeline_reference,
        status_before=ev.status_before,
        status_after=ev.status_after,
        relevant_character_ids=[int(x) for x in cids if str(x).isdigit()],
        relevant_characters=chars,
        lore_refs=lrefs if isinstance(lrefs, list) else [],
        notes=ev.notes,
        created_at=ev.created_at,
    )


def list_bloodlines(
    db: Session,
    search: str = "",
    universe_id: int | None = None,
    status: str = "",
    sort: str = "updated_desc",
) -> list[BloodlineSummaryRead]:
    stmt = select(Bloodline)
    if universe_id is not None:
        stmt = stmt.where(Bloodline.universe_id == universe_id)
    if status:
        stmt = stmt.where(func.lower(Bloodline.status) == status.strip().lower())
    if search.strip():
        q = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                Bloodline.name.ilike(q),
                Bloodline.alt_names.ilike(q),
                Bloodline.description.ilike(q),
                Bloodline.origin.ilike(q),
                Bloodline.tags.ilike(q),
            )
        )
    if sort == "name_asc":
        stmt = stmt.order_by(Bloodline.name.asc())
    elif sort == "status_asc":
        stmt = stmt.order_by(Bloodline.status.asc(), Bloodline.name.asc())
    else:
        stmt = stmt.order_by(Bloodline.updated_at.desc(), Bloodline.id.desc())
    return [_bloodline_summary(db, bl) for bl in db.scalars(stmt).all()]


def get_bloodline_detail(db: Session, bloodline_id: int) -> BloodlineDetailRead | None:
    bl = db.get(Bloodline, bloodline_id)
    if bl is None:
        return None
    summary = _bloodline_summary(db, bl)
    branches = [
        _branch_to_read(db, br)
        for br in db.scalars(
            select(BloodlineBranch).where(BloodlineBranch.bloodline_id == bl.id).order_by(BloodlineBranch.id.asc())
        ).all()
    ]
    memberships = []
    for m in db.scalars(select(BloodlineMembership).where(BloodlineMembership.bloodline_id == bl.id).order_by(BloodlineMembership.id.asc())).all():
        ch = db.get(Character, m.character_id)
        if not ch:
            continue
        br = db.get(BloodlineBranch, m.branch_id) if m.branch_id else None
        memberships.append(
            BloodlineMembershipRead(
                id=m.id,
                bloodline_id=m.bloodline_id,
                branch_id=m.branch_id,
                branch_name=br.name if br else None,
                character=_char_mini(ch),
                lineage_type=m.lineage_type,
                generation_label=m.generation_label,
                is_confirmed=m.is_confirmed,
                notes=m.notes,
                created_at=m.created_at,
            )
        )
    traits = []
    for bt in db.scalars(select(BloodlineTrait).where(BloodlineTrait.bloodline_id == bl.id)).all():
        tr = db.get(InheritedTrait, bt.trait_id)
        if not tr:
            continue
        br = db.get(BloodlineBranch, bt.branch_id) if bt.branch_id else None
        traits.append(
            BloodlineTraitLinkRead(
                id=bt.id,
                bloodline_id=bt.bloodline_id,
                branch_id=bt.branch_id,
                branch_name=br.name if br else None,
                trait=_trait_to_read(db, tr),
                notes=bt.notes,
            )
        )
    events = [
        _event_to_read(db, ev)
        for ev in db.scalars(
            select(BloodlineHistoricalEvent)
            .where(BloodlineHistoricalEvent.bloodline_id == bl.id)
            .order_by(BloodlineHistoricalEvent.created_at.desc(), BloodlineHistoricalEvent.id.desc())
        ).all()
    ]
    return BloodlineDetailRead(
        **summary.model_dump(),
        historical_background=bl.historical_background,
        special_characteristics=bl.special_characteristics,
        political_significance=bl.political_significance,
        notes=bl.notes,
        branches=branches,
        memberships=memberships,
        traits=traits,
        events=events,
    )


def create_bloodline(db: Session, data: BloodlineCreate) -> BloodlineDetailRead:
    now = utc_now()
    bl = Bloodline(
        universe_id=data.universe_id,
        name=data.name.strip(),
        alt_names=data.alt_names.strip(),
        description=data.description.strip(),
        origin=data.origin.strip(),
        founding_ancestor_id=data.founding_ancestor_id,
        primary_location_id=data.primary_location_id,
        civilization_id=data.civilization_id,
        species_id=data.species_id,
        historical_background=data.historical_background.strip(),
        special_characteristics=data.special_characteristics.strip(),
        political_significance=data.political_significance.strip(),
        status=data.status.strip() or "Active",
        canon_status=data.canon_status.strip() or "Confirmed Canon",
        tags=data.tags.strip(),
        notes=data.notes.strip(),
        created_at=now,
        updated_at=now,
    )
    db.add(bl)
    db.commit()
    return get_bloodline_detail(db, bl.id)  # type: ignore[return-value]


def update_bloodline(db: Session, bloodline_id: int, data: BloodlineUpdate) -> BloodlineDetailRead | None:
    bl = db.get(Bloodline, bloodline_id)
    if bl is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if isinstance(v, str):
            v = v.strip()
        setattr(bl, k, v)
    bl.updated_at = utc_now()
    db.commit()
    return get_bloodline_detail(db, bl.id)


def delete_bloodline(db: Session, bloodline_id: int) -> bool:
    bl = db.get(Bloodline, bloodline_id)
    if bl is None:
        return False
    db.delete(bl)
    db.commit()
    return True


def _branch_creates_cycle(db: Session, branch_id: int, new_parent_id: int | None) -> bool:
    cur = new_parent_id
    seen: set[int] = set()
    while cur is not None:
        if cur == branch_id or cur in seen:
            return True
        seen.add(cur)
        parent = db.get(BloodlineBranch, cur)
        cur = parent.parent_branch_id if parent else None
    return False


def create_branch(db: Session, bloodline_id: int, data: BloodlineBranchCreate) -> BloodlineBranchRead:
    bl = db.get(Bloodline, bloodline_id)
    if bl is None:
        raise ValueError("Bloodline not found.")
    if data.parent_branch_id is not None:
        pbr = db.get(BloodlineBranch, data.parent_branch_id)
        if pbr is None or pbr.bloodline_id != bloodline_id:
            raise ValueError("Parent branch must belong to the same bloodline.")
    now = utc_now()
    br = BloodlineBranch(
        bloodline_id=bloodline_id,
        parent_branch_id=data.parent_branch_id,
        founding_character_id=data.founding_character_id,
        primary_location_id=data.primary_location_id,
        name=data.name.strip(),
        origin=data.origin.strip(),
        description=data.description.strip(),
        historical_background=data.historical_background.strip(),
        distinguishing_traits=data.distinguishing_traits.strip(),
        status=data.status.strip() or "Active",
        notes=data.notes.strip(),
        created_at=now,
        updated_at=now,
    )
    bl.updated_at = now
    db.add(br)
    db.commit()
    db.refresh(br)
    return _branch_to_read(db, br)


def update_branch(db: Session, branch_id: int, data: BloodlineBranchUpdate) -> BloodlineBranchRead | None:
    br = db.get(BloodlineBranch, branch_id)
    if br is None:
        return None
    updates = data.model_dump(exclude_unset=True)
    if "parent_branch_id" in updates and updates["parent_branch_id"] is not None:
        if _branch_creates_cycle(db, br.id, updates["parent_branch_id"]):
            raise ValueError("A branch cannot be placed under itself or its own sub-branch.")
    for k, v in updates.items():
        if isinstance(v, str):
            v = v.strip()
        setattr(br, k, v)
    br.updated_at = utc_now()
    db.commit()
    db.refresh(br)
    return _branch_to_read(db, br)


def delete_branch(db: Session, branch_id: int) -> bool:
    br = db.get(BloodlineBranch, branch_id)
    if br is None:
        return False
    db.delete(br)
    db.commit()
    return True


def add_bloodline_member(db: Session, bloodline_id: int, data: BloodlineMembershipCreate) -> BloodlineMembershipRead:
    bl = db.get(Bloodline, bloodline_id)
    if bl is None:
        raise ValueError("Bloodline not found.")
    ch = _get_char_or_raise(db, data.character_id)
    if data.branch_id is not None:
        br = db.get(BloodlineBranch, data.branch_id)
        if br is None or br.bloodline_id != bloodline_id:
            raise ValueError("Branch must belong to the same bloodline.")
    existing = db.scalar(
        select(BloodlineMembership).where(
            BloodlineMembership.bloodline_id == bloodline_id,
            BloodlineMembership.character_id == ch.id,
            BloodlineMembership.branch_id == data.branch_id,
        )
    )
    if existing:
        raise ValueError(f"'{ch.full_name}' is already recorded in this bloodline/branch.")
    now = utc_now()
    m = BloodlineMembership(
        bloodline_id=bloodline_id,
        branch_id=data.branch_id,
        character_id=ch.id,
        lineage_type=data.lineage_type.strip() or "Biological",
        generation_label=data.generation_label.strip(),
        is_confirmed=data.is_confirmed,
        notes=data.notes.strip(),
        created_at=now,
    )
    bl.updated_at = now
    db.add(m)
    db.commit()
    db.refresh(m)
    br = db.get(BloodlineBranch, m.branch_id) if m.branch_id else None
    return BloodlineMembershipRead(
        id=m.id,
        bloodline_id=m.bloodline_id,
        branch_id=m.branch_id,
        branch_name=br.name if br else None,
        character=_char_mini(ch),
        lineage_type=m.lineage_type,
        generation_label=m.generation_label,
        is_confirmed=m.is_confirmed,
        notes=m.notes,
        created_at=m.created_at,
    )


def delete_bloodline_member(db: Session, membership_id: int) -> bool:
    m = db.get(BloodlineMembership, membership_id)
    if m is None:
        return False
    db.delete(m)
    db.commit()
    return True


def add_bloodline_event(db: Session, bloodline_id: int, data: BloodlineEventCreate) -> BloodlineEventRead:
    bl = db.get(Bloodline, bloodline_id)
    if bl is None:
        raise ValueError("Bloodline not found.")
    now = utc_now()
    ev = BloodlineHistoricalEvent(
        bloodline_id=bloodline_id,
        branch_id=data.branch_id,
        event_type=data.event_type.strip() or "Other",
        name=data.name.strip(),
        description=data.description.strip(),
        location_id=data.location_id,
        timeline_reference=data.timeline_reference.strip(),
        status_before=data.status_before.strip() or bl.status,
        status_after=data.status_after.strip(),
        relevant_character_ids_json=json.dumps(data.relevant_character_ids),
        lore_refs_json=json.dumps(data.lore_refs, ensure_ascii=False),
        notes=data.notes.strip(),
        created_at=now,
    )
    if data.apply_status_to_bloodline and data.status_after.strip():
        if data.branch_id:
            br = db.get(BloodlineBranch, data.branch_id)
            if br:
                br.status = data.status_after.strip()
                br.updated_at = now
        else:
            bl.status = data.status_after.strip()
    bl.updated_at = now
    db.add(ev)
    db.commit()
    db.refresh(ev)
    return _event_to_read(db, ev)


def delete_bloodline_event(db: Session, event_id: int) -> bool:
    ev = db.get(BloodlineHistoricalEvent, event_id)
    if ev is None:
        return False
    db.delete(ev)
    db.commit()
    return True


def get_bloodline_lineage(db: Session, bloodline_id: int) -> BloodlineLineageResponse | None:
    detail = get_bloodline_detail(db, bloodline_id)
    if detail is None:
        return None
    member_ids = {m.character.id for m in detail.memberships}
    # Expressions only for characters explicitly recorded (never auto-assigned)
    expr_map: dict[int, list[dict[str, Any]]] = {}
    if member_ids:
        for ex in db.scalars(
            select(CharacterTraitExpression).where(CharacterTraitExpression.character_id.in_(member_ids))
        ).all():
            tr = db.get(InheritedTrait, ex.trait_id)
            if tr:
                expr_map.setdefault(ex.character_id, []).append({
                    "trait_id": tr.id,
                    "trait_name": tr.name,
                    "expression_status": ex.expression_status,
                })

    ancestry_edges: list[dict[str, Any]] = []
    if member_ids:
        for r in db.scalars(
            select(CharacterRelationship).where(
                CharacterRelationship.source_character_id.in_(member_ids),
                CharacterRelationship.target_character_id.in_(member_ids),
            )
        ).all():
            t = r.relationship_type.strip().lower()
            if t in PARENT_TYPES | GRANDPARENT_TYPES:
                ancestry_edges.append({
                    "relationship_id": r.id,
                    "from_character_id": r.source_character_id,
                    "to_character_id": r.target_character_id,
                    "label": r.relationship_type,
                    "lineage_kind": r.lineage_kind,
                })
            elif t in CHILD_TYPES | GRANDCHILD_TYPES:
                ancestry_edges.append({
                    "relationship_id": r.id,
                    "from_character_id": r.target_character_id,
                    "to_character_id": r.source_character_id,
                    "label": r.reverse_label or "Parent",
                    "lineage_kind": r.lineage_kind,
                })

    members_out = [
        {
            "membership_id": m.id,
            "character": m.character.model_dump(),
            "branch_id": m.branch_id,
            "branch_name": m.branch_name,
            "lineage_type": m.lineage_type,
            "generation_label": m.generation_label,
            "is_confirmed": m.is_confirmed,
            "expressions": expr_map.get(m.character.id, []),
        }
        for m in detail.memberships
    ]

    summary = BloodlineSummaryRead(**{k: getattr(detail, k) for k in BloodlineSummaryRead.model_fields})
    return BloodlineLineageResponse(
        bloodline=summary,
        branches=[b.model_dump() for b in detail.branches],
        members=members_out,
        ancestry_edges=ancestry_edges,
        traits=detail.traits,
    )


# ==================== INHERITED TRAITS & EXPRESSIONS ====================


def list_traits(
    db: Session,
    search: str = "",
    universe_id: int | None = None,
    category: str = "",
) -> list[InheritedTraitRead]:
    stmt = select(InheritedTrait)
    if universe_id is not None:
        stmt = stmt.where(InheritedTrait.universe_id == universe_id)
    if category:
        stmt = stmt.where(func.lower(InheritedTrait.category) == category.strip().lower())
    if search.strip():
        q = f"%{search.strip()}%"
        stmt = stmt.where(
            or_(
                InheritedTrait.name.ilike(q),
                InheritedTrait.description.ilike(q),
                InheritedTrait.inheritance_conditions.ilike(q),
                InheritedTrait.known_exceptions.ilike(q),
            )
        )
    stmt = stmt.order_by(InheritedTrait.updated_at.desc(), InheritedTrait.id.desc())
    return [_trait_to_read(db, tr) for tr in db.scalars(stmt).all()]


def create_trait(db: Session, data: InheritedTraitCreate) -> InheritedTraitRead:
    now = utc_now()
    tr = InheritedTrait(
        universe_id=data.universe_id,
        name=data.name.strip(),
        category=data.category.strip() or "Physical",
        description=data.description.strip(),
        origin=data.origin.strip(),
        inheritance_conditions=data.inheritance_conditions.strip(),
        known_exceptions=data.known_exceptions.strip(),
        linked_lore_id=data.linked_lore_id,
        canon_status=data.canon_status.strip() or "Confirmed Canon",
        notes=data.notes.strip(),
        created_at=now,
        updated_at=now,
    )
    db.add(tr)
    db.commit()
    db.refresh(tr)
    return _trait_to_read(db, tr)


def update_trait(db: Session, trait_id: int, data: InheritedTraitUpdate) -> InheritedTraitRead | None:
    tr = db.get(InheritedTrait, trait_id)
    if tr is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if isinstance(v, str):
            v = v.strip()
        setattr(tr, k, v)
    tr.updated_at = utc_now()
    db.commit()
    db.refresh(tr)
    return _trait_to_read(db, tr)


def delete_trait(db: Session, trait_id: int) -> bool:
    tr = db.get(InheritedTrait, trait_id)
    if tr is None:
        return False
    db.delete(tr)
    db.commit()
    return True


def link_trait_to_bloodline(db: Session, bloodline_id: int, data: BloodlineTraitLinkCreate) -> BloodlineTraitLinkRead:
    bl = db.get(Bloodline, bloodline_id)
    if bl is None:
        raise ValueError("Bloodline not found.")
    tr = db.get(InheritedTrait, data.trait_id)
    if tr is None:
        raise ValueError("Inherited trait not found.")
    existing = db.scalar(
        select(BloodlineTrait).where(
            BloodlineTrait.bloodline_id == bloodline_id,
            BloodlineTrait.branch_id == data.branch_id,
            BloodlineTrait.trait_id == data.trait_id,
        )
    )
    if existing:
        raise ValueError("This trait is already linked to that bloodline/branch.")
    bt = BloodlineTrait(
        bloodline_id=bloodline_id,
        branch_id=data.branch_id,
        trait_id=data.trait_id,
        notes=data.notes.strip(),
        created_at=utc_now(),
    )
    db.add(bt)
    db.commit()
    db.refresh(bt)
    br = db.get(BloodlineBranch, bt.branch_id) if bt.branch_id else None
    return BloodlineTraitLinkRead(
        id=bt.id,
        bloodline_id=bt.bloodline_id,
        branch_id=bt.branch_id,
        branch_name=br.name if br else None,
        trait=_trait_to_read(db, tr),
        notes=bt.notes,
    )


def unlink_trait_from_bloodline(db: Session, link_id: int) -> bool:
    bt = db.get(BloodlineTrait, link_id)
    if bt is None:
        return False
    db.delete(bt)
    db.commit()
    return True


def list_character_trait_expressions(db: Session, character_id: int) -> list[CharacterTraitExpressionRead]:
    out = []
    for ex in db.scalars(
        select(CharacterTraitExpression).where(CharacterTraitExpression.character_id == character_id)
    ).all():
        ch = db.get(Character, ex.character_id)
        tr = db.get(InheritedTrait, ex.trait_id)
        bl = db.get(Bloodline, ex.bloodline_id) if ex.bloodline_id else None
        if ch and tr:
            out.append(
                CharacterTraitExpressionRead(
                    id=ex.id,
                    character_id=ex.character_id,
                    character_name=ch.full_name,
                    trait_id=ex.trait_id,
                    trait_name=tr.name,
                    trait_category=tr.category,
                    bloodline_id=ex.bloodline_id,
                    bloodline_name=bl.name if bl else None,
                    expression_status=ex.expression_status,
                    notes=ex.notes,
                    updated_at=ex.updated_at,
                )
            )
    return out


def upsert_character_trait_expression(
    db: Session, character_id: int, data: CharacterTraitExpressionCreate
) -> CharacterTraitExpressionRead:
    ch = _get_char_or_raise(db, character_id)
    tr = db.get(InheritedTrait, data.trait_id)
    if tr is None:
        raise ValueError("Inherited trait not found.")
    now = utc_now()
    ex = db.scalar(
        select(CharacterTraitExpression).where(
            CharacterTraitExpression.character_id == character_id,
            CharacterTraitExpression.trait_id == data.trait_id,
        )
    )
    if ex is None:
        ex = CharacterTraitExpression(
            character_id=character_id,
            trait_id=data.trait_id,
            bloodline_id=data.bloodline_id,
            expression_status=data.expression_status.strip() or "Expressed",
            notes=data.notes.strip(),
            created_at=now,
            updated_at=now,
        )
        db.add(ex)
    else:
        ex.bloodline_id = data.bloodline_id
        ex.expression_status = data.expression_status.strip() or "Expressed"
        ex.notes = data.notes.strip()
        ex.updated_at = now
    db.commit()
    db.refresh(ex)
    bl = db.get(Bloodline, ex.bloodline_id) if ex.bloodline_id else None
    return CharacterTraitExpressionRead(
        id=ex.id,
        character_id=ex.character_id,
        character_name=ch.full_name,
        trait_id=ex.trait_id,
        trait_name=tr.name,
        trait_category=tr.category,
        bloodline_id=ex.bloodline_id,
        bloodline_name=bl.name if bl else None,
        expression_status=ex.expression_status,
        notes=ex.notes,
        updated_at=ex.updated_at,
    )


def delete_character_trait_expression(db: Session, expr_id: int) -> bool:
    ex = db.get(CharacterTraitExpression, expr_id)
    if ex is None:
        return False
    db.delete(ex)
    db.commit()
    return True


def global_relationship_search(
    db: Session,
    q: str,
    universe_id: int | None = None,
    status: str = "",
) -> list[RelationshipSearchResult]:
    results: list[RelationshipSearchResult] = []
    term = q.strip().lower()
    if not term:
        return results

    rel_res = list_relationships(db, search=term, universe_id=universe_id, status=status, limit=40)
    for r in rel_res["items"]:
        results.append(
            RelationshipSearchResult(
                entity_type="relationship",
                id=r.id,
                title=f"{r.source_character.full_name} → {r.relationship_type} → {r.target_character.full_name}",
                subtitle=r.description or f"{r.category} ({r.reverse_label})",
                status=r.status,
                category=r.category,
                universe_name=r.universe_name,
            )
        )

    for bl in list_bloodlines(db, search=term, universe_id=universe_id, status=status):
        results.append(
            RelationshipSearchResult(
                entity_type="bloodline",
                id=bl.id,
                title=bl.name,
                subtitle=bl.description or bl.origin or f"{bl.member_count} members, {bl.branch_count} branches",
                status=bl.status,
                category="Bloodline",
                universe_name=bl.universe_name,
            )
        )

    br_stmt = select(BloodlineBranch).where(
        or_(BloodlineBranch.name.ilike(f"%{term}%"), BloodlineBranch.description.ilike(f"%{term}%"))
    )
    for br in db.scalars(br_stmt).all():
        bl = db.get(Bloodline, br.bloodline_id)
        if universe_id is not None and (not bl or bl.universe_id != universe_id):
            continue
        if status and br.status.lower() != status.lower():
            continue
        results.append(
            RelationshipSearchResult(
                entity_type="branch",
                id=br.id,
                parent_id=br.bloodline_id,
                title=br.name,
                subtitle=f"Branch of {bl.name if bl else 'Bloodline'}",
                status=br.status,
                category="Branch",
            )
        )

    for tr in list_traits(db, search=term, universe_id=universe_id):
        results.append(
            RelationshipSearchResult(
                entity_type="trait",
                id=tr.id,
                title=tr.name,
                subtitle=tr.inheritance_conditions or tr.description or tr.category,
                status=tr.canon_status,
                category=tr.category,
                universe_name=tr.universe_name,
            )
        )

    ev_stmt = select(BloodlineHistoricalEvent).where(
        or_(BloodlineHistoricalEvent.name.ilike(f"%{term}%"), BloodlineHistoricalEvent.description.ilike(f"%{term}%"))
    )
    for ev in db.scalars(ev_stmt).all():
        bl = db.get(Bloodline, ev.bloodline_id)
        if universe_id is not None and (not bl or bl.universe_id != universe_id):
            continue
        results.append(
            RelationshipSearchResult(
                entity_type="event",
                id=ev.id,
                parent_id=ev.bloodline_id,
                title=ev.name,
                subtitle=f"{ev.event_type} · {bl.name if bl else 'Bloodline'}",
                status=ev.status_after or ev.status_before,
                category=ev.event_type,
            )
        )

    return results
