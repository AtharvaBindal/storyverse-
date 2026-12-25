"""REST API endpoints for Storyverse V0.6: Relationships, Family Trees & Bloodlines."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

import app.config as config
from app.database import get_db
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
    CharacterConnectionsSummary,
    CharacterTraitExpressionCreate,
    CharacterTraitExpressionRead,
    FamilyTreeResponse,
    InheritedTraitCreate,
    InheritedTraitRead,
    InheritedTraitUpdate,
    RelationshipCreate,
    RelationshipDetailRead,
    RelationshipHistoryCreate,
    RelationshipHistoryRead,
    RelationshipSearchResult,
    RelationshipTypeCreate,
    RelationshipTypeRead,
    RelationshipUpdate,
)
from app.services import relationship_service

router = APIRouter(prefix="/api", tags=["Relationships & Bloodlines"])


@router.get("/relationship-meta")
def get_relationship_meta() -> dict:
    return {
        "categories": list(config.RELATIONSHIP_CATEGORIES),
        "statuses": list(config.RELATIONSHIP_STATUSES),
        "lineage_kinds": list(config.LINEAGE_KINDS),
        "bloodline_statuses": list(config.BLOODLINE_STATUSES),
        "membership_types": list(config.BLOODLINE_MEMBERSHIP_TYPES),
        "event_types": list(config.BLOODLINE_EVENT_TYPES),
        "trait_categories": list(config.TRAIT_CATEGORIES),
        "expression_states": list(config.TRAIT_EXPRESSION_STATES),
    }


# ==================== RELATIONSHIP TYPES ====================


@router.get("/relationship-types", response_model=list[RelationshipTypeRead])
def list_rel_types(db: Session = Depends(get_db)):
    return relationship_service.list_relationship_types(db)


@router.post("/relationship-types", response_model=RelationshipTypeRead, status_code=201)
def create_rel_type(data: RelationshipTypeCreate, db: Session = Depends(get_db)):
    try:
        return relationship_service.create_relationship_type(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


# ==================== CHARACTER RELATIONSHIPS ====================


@router.get("/relationships/search", response_model=list[RelationshipSearchResult])
def search_relationships(
    q: str = Query(default=""),
    universe_id: int | None = Query(default=None),
    status: str = Query(default=""),
    db: Session = Depends(get_db),
):
    return relationship_service.global_relationship_search(db, q=q, universe_id=universe_id, status=status)


@router.get("/relationships")
def list_rels(
    search: str = Query(default=""),
    universe_id: int | None = Query(default=None),
    character_id: int | None = Query(default=None),
    category: str = Query(default=""),
    relationship_type: str = Query(default=""),
    status: str = Query(default=""),
    sort: str = Query(default="updated_desc"),
    limit: int = Query(default=120, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
):
    return relationship_service.list_relationships(
        db, search=search, universe_id=universe_id, character_id=character_id,
        category=category, relationship_type=relationship_type, status=status,
        sort=sort, limit=limit, offset=offset,
    )


@router.post("/relationships", response_model=RelationshipDetailRead, status_code=201)
def create_rel(data: RelationshipCreate, db: Session = Depends(get_db)):
    try:
        return relationship_service.create_relationship(db, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/relationships/{rel_id}", response_model=RelationshipDetailRead)
def get_rel(rel_id: int, db: Session = Depends(get_db)):
    item = relationship_service.get_relationship(db, rel_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Relationship not found.")
    return item


@router.patch("/relationships/{rel_id}", response_model=RelationshipDetailRead)
def update_rel(rel_id: int, data: RelationshipUpdate, db: Session = Depends(get_db)):
    try:
        item = relationship_service.update_relationship(db, rel_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if item is None:
        raise HTTPException(status_code=404, detail="Relationship not found.")
    return item


@router.delete("/relationships/{rel_id}", status_code=204)
def delete_rel(rel_id: int, db: Session = Depends(get_db)):
    if not relationship_service.delete_relationship(db, rel_id):
        raise HTTPException(status_code=404, detail="Relationship not found.")


@router.post("/relationships/{rel_id}/history", response_model=RelationshipHistoryRead, status_code=201)
def add_rel_history(rel_id: int, data: RelationshipHistoryCreate, db: Session = Depends(get_db)):
    try:
        return relationship_service.add_relationship_history(db, rel_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/relationship-history/{history_id}", status_code=204)
def delete_rel_history(history_id: int, db: Session = Depends(get_db)):
    if not relationship_service.delete_relationship_history(db, history_id):
        raise HTTPException(status_code=404, detail="Relationship history entry not found.")


# ==================== CHARACTER CONNECTIONS & FAMILY TREE ====================


@router.get("/characters/{character_id}/connections", response_model=CharacterConnectionsSummary)
def get_char_connections(character_id: int, db: Session = Depends(get_db)):
    summary = relationship_service.get_character_connections_summary(db, character_id)
    if summary is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return summary


@router.get("/characters/{character_id}/family-tree", response_model=FamilyTreeResponse)
def get_char_family_tree(
    character_id: int,
    max_generations: int = Query(default=3, ge=1, le=6),
    db: Session = Depends(get_db),
):
    tree = relationship_service.get_family_tree(db, character_id, max_generations=max_generations)
    if tree is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return tree


@router.post("/characters/{character_id}/trait-expressions", response_model=CharacterTraitExpressionRead, status_code=201)
def upsert_trait_expression(character_id: int, data: CharacterTraitExpressionCreate, db: Session = Depends(get_db)):
    try:
        return relationship_service.upsert_character_trait_expression(db, character_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/trait-expressions/{expr_id}", status_code=204)
def delete_trait_expression(expr_id: int, db: Session = Depends(get_db)):
    if not relationship_service.delete_character_trait_expression(db, expr_id):
        raise HTTPException(status_code=404, detail="Trait expression record not found.")


# ==================== BLOODLINES, BRANCHES & EVENTS ====================


@router.get("/bloodlines", response_model=list[BloodlineSummaryRead])
def list_bloodlines(
    search: str = Query(default=""),
    universe_id: int | None = Query(default=None),
    status: str = Query(default=""),
    sort: str = Query(default="updated_desc"),
    db: Session = Depends(get_db),
):
    return relationship_service.list_bloodlines(db, search=search, universe_id=universe_id, status=status, sort=sort)


@router.post("/bloodlines", response_model=BloodlineDetailRead, status_code=201)
def create_bloodline(data: BloodlineCreate, db: Session = Depends(get_db)):
    return relationship_service.create_bloodline(db, data)


@router.get("/bloodlines/{bloodline_id}", response_model=BloodlineDetailRead)
def get_bloodline(bloodline_id: int, db: Session = Depends(get_db)):
    item = relationship_service.get_bloodline_detail(db, bloodline_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Bloodline not found.")
    return item


@router.get("/bloodlines/{bloodline_id}/lineage", response_model=BloodlineLineageResponse)
def get_bloodline_lineage(bloodline_id: int, db: Session = Depends(get_db)):
    item = relationship_service.get_bloodline_lineage(db, bloodline_id)
    if item is None:
        raise HTTPException(status_code=404, detail="Bloodline not found.")
    return item


@router.patch("/bloodlines/{bloodline_id}", response_model=BloodlineDetailRead)
def update_bloodline(bloodline_id: int, data: BloodlineUpdate, db: Session = Depends(get_db)):
    item = relationship_service.update_bloodline(db, bloodline_id, data)
    if item is None:
        raise HTTPException(status_code=404, detail="Bloodline not found.")
    return item


@router.delete("/bloodlines/{bloodline_id}", status_code=204)
def delete_bloodline(bloodline_id: int, db: Session = Depends(get_db)):
    if not relationship_service.delete_bloodline(db, bloodline_id):
        raise HTTPException(status_code=404, detail="Bloodline not found.")


@router.post("/bloodlines/{bloodline_id}/branches", response_model=BloodlineBranchRead, status_code=201)
def create_branch(bloodline_id: int, data: BloodlineBranchCreate, db: Session = Depends(get_db)):
    try:
        return relationship_service.create_branch(db, bloodline_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch("/bloodline-branches/{branch_id}", response_model=BloodlineBranchRead)
def update_branch(branch_id: int, data: BloodlineBranchUpdate, db: Session = Depends(get_db)):
    try:
        item = relationship_service.update_branch(db, branch_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if item is None:
        raise HTTPException(status_code=404, detail="Bloodline branch not found.")
    return item


@router.delete("/bloodline-branches/{branch_id}", status_code=204)
def delete_branch(branch_id: int, db: Session = Depends(get_db)):
    if not relationship_service.delete_branch(db, branch_id):
        raise HTTPException(status_code=404, detail="Bloodline branch not found.")


@router.post("/bloodlines/{bloodline_id}/members", response_model=BloodlineMembershipRead, status_code=201)
def add_member(bloodline_id: int, data: BloodlineMembershipCreate, db: Session = Depends(get_db)):
    try:
        return relationship_service.add_bloodline_member(db, bloodline_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/bloodline-members/{membership_id}", status_code=204)
def delete_member(membership_id: int, db: Session = Depends(get_db)):
    if not relationship_service.delete_bloodline_member(db, membership_id):
        raise HTTPException(status_code=404, detail="Bloodline membership not found.")


@router.post("/bloodlines/{bloodline_id}/events", response_model=BloodlineEventRead, status_code=201)
def add_event(bloodline_id: int, data: BloodlineEventCreate, db: Session = Depends(get_db)):
    try:
        return relationship_service.add_bloodline_event(db, bloodline_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/bloodline-events/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    if not relationship_service.delete_bloodline_event(db, event_id):
        raise HTTPException(status_code=404, detail="Bloodline historical event not found.")


@router.post("/bloodlines/{bloodline_id}/traits", response_model=BloodlineTraitLinkRead, status_code=201)
def link_bloodline_trait(bloodline_id: int, data: BloodlineTraitLinkCreate, db: Session = Depends(get_db)):
    try:
        return relationship_service.link_trait_to_bloodline(db, bloodline_id, data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/bloodline-traits/{link_id}", status_code=204)
def unlink_bloodline_trait(link_id: int, db: Session = Depends(get_db)):
    if not relationship_service.unlink_trait_from_bloodline(db, link_id):
        raise HTTPException(status_code=404, detail="Bloodline trait link not found.")


# ==================== INHERITED TRAITS ====================


@router.get("/inherited-traits", response_model=list[InheritedTraitRead])
def list_traits(
    search: str = Query(default=""),
    universe_id: int | None = Query(default=None),
    category: str = Query(default=""),
    db: Session = Depends(get_db),
):
    return relationship_service.list_traits(db, search=search, universe_id=universe_id, category=category)


@router.post("/inherited-traits", response_model=InheritedTraitRead, status_code=201)
def create_trait(data: InheritedTraitCreate, db: Session = Depends(get_db)):
    return relationship_service.create_trait(db, data)


@router.patch("/inherited-traits/{trait_id}", response_model=InheritedTraitRead)
def update_trait(trait_id: int, data: InheritedTraitUpdate, db: Session = Depends(get_db)):
    item = relationship_service.update_trait(db, trait_id, data)
    if item is None:
        raise HTTPException(status_code=404, detail="Inherited trait not found.")
    return item


@router.delete("/inherited-traits/{trait_id}", status_code=204)
def delete_trait(trait_id: int, db: Session = Depends(get_db)):
    if not relationship_service.delete_trait(db, trait_id):
        raise HTTPException(status_code=404, detail="Inherited trait not found.")
