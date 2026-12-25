"""Validated JSON export and duplicate-safe import service (V0.6).

Exports schema_version 6 preserving:
  Universes -> Series -> Books/Projects -> Parts -> Characters -> World Builder
  -> Lore Database -> Relationships, Family Trees, Bloodlines & Inherited Traits.

Backward compatible with V0.1–V0.5 JSON exports.
"""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

import app.config as config
from app.models.character import (
    Character,
    CharacterAbility,
    CharacterAlias,
    CharacterAppearance,
    CharacterBackground,
    CharacterDevelopment,
    CharacterDialogueProfile,
    CharacterDialogueSample,
    CharacterGoal,
    CharacterPersonality,
    CharacterProjectAssociation,
    CharacterPsychology,
    CharacterSkill,
)
from app.models.continuity import ContinuityIssue, PlotThread
from app.models.lore import (
    ArtifactHistoryEvent,
    LoreCategory,
    LoreEntityAssociation,
    LoreEntry,
    LoreReference,
    LoreRelationship,
    LoreVersion,
)
from app.models.part import Part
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
from app.models.series import Series
from app.models.story import Chapter, ChapterContent, ChapterTreatment, Scene, StoryRevision, TreatmentTemplate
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
from app.models.world import (
    CharacterCivilization,
    CharacterLocation,
    CharacterSpecies,
    Civilization,
    Location,
    LocationCivilization,
    LocationSpecies,
    LocationType,
    MapAsset,
    MapMarker,
    PlanetDetails,
    Species,
)
from app.schemas.character import (
    AbilityCreate,
    AppearanceSchema,
    BackgroundSchema,
    DialogueProfileSchema,
    DialogueSampleCreate,
    GoalSchema,
    PersonalitySchema,
    PsychologySchema,
    SkillCreate,
)
from app.schemas.settings import ExportDataPayload, ImportRequest, ImportSummary
from app.schemas.world import PlanetDetailsSchema
from app.services import character_service, lore_service, world_service
from app.services.settings_service import get_or_create_settings
from app.utils.time_utils import utc_now

EXPORT_FORMAT = "storyverse-export"
EXPORT_SCHEMA_VERSION = 10


def export_all_data(db: Session) -> ExportDataPayload:
    universes = list(db.scalars(select(Universe).order_by(Universe.id.asc())).all())
    series_list = list(
        db.scalars(select(Series).order_by(Series.universe_id.asc(), Series.series_order.asc(), Series.id.asc())).all()
    )
    projects = list(db.scalars(select(Project).order_by(Project.id.asc())).all())
    parts = list(
        db.scalars(select(Part).order_by(Part.project_id.asc(), Part.part_number.asc(), Part.id.asc())).all()
    )
    char_ids = [int(cid) for cid in db.scalars(select(Character.id).order_by(Character.id.asc())).all()]
    settings = get_or_create_settings(db)

    universe_export = [
        {
            "export_id": u.id,
            "name": u.name,
            "description": u.description,
            "cover_image_note": u.cover_image_path,
            "created_at": u.created_at.isoformat() if u.created_at else None,
            "updated_at": u.updated_at.isoformat() if u.updated_at else None,
        }
        for u in universes
    ]

    series_export = [
        {
            "export_id": s.id,
            "universe_export_id": s.universe_id,
            "universe_name": s.universe.name if s.universe else None,
            "name": s.name,
            "description": s.description,
            "series_order": s.series_order,
            "status": s.status,
            "cover_image_note": s.cover_image_path,
            "created_at": s.created_at.isoformat() if s.created_at else None,
            "updated_at": s.updated_at.isoformat() if s.updated_at else None,
        }
        for s in series_list
    ]

    project_export = [
        {
            "export_id": p.id,
            "universe_export_id": p.universe_id,
            "universe_name": p.universe.name if p.universe else None,
            "series_export_id": p.series_id,
            "series_name": p.series.name if p.series else None,
            "book_number": p.book_number,
            "title": p.title,
            "description": p.description,
            "project_type": p.project_type,
            "status": p.status,
            "genre": p.genre,
            "tags": p.tags,
            "start_date": p.start_date.isoformat() if p.start_date else None,
            "target_completion_date": p.target_completion_date.isoformat() if p.target_completion_date else None,
            "cover_image_note": p.cover_image_path,
            "created_at": p.created_at.isoformat() if p.created_at else None,
            "updated_at": p.updated_at.isoformat() if p.updated_at else None,
        }
        for p in projects
    ]

    part_export = [
        {
            "export_id": pt.id,
            "project_export_id": pt.project_id,
            "project_title": pt.project.title if pt.project else None,
            "title": pt.title,
            "description": pt.description,
            "part_number": pt.part_number,
            "status": pt.status,
            "created_at": pt.created_at.isoformat() if pt.created_at else None,
            "updated_at": pt.updated_at.isoformat() if pt.updated_at else None,
        }
        for pt in parts
    ]

    characters_export: list[dict[str, Any]] = []
    for cid in char_ids:
        full = character_service.get_character_full(db, cid)
        if full is None:
            continue
        d = full.model_dump(mode="json")
        d["export_id"] = d["id"]
        d["universe_export_id"] = d["universe_id"]
        d["profile_image_note"] = d.get("profile_image_path")
        for a in d.get("associations", []):
            a["series_export_id"] = a.get("series_id")
            a["project_export_id"] = a.get("project_id")
        for dev in d.get("developments", []):
            dev["universe_export_id"] = dev.get("universe_id")
            dev["series_export_id"] = dev.get("series_id")
            dev["project_export_id"] = dev.get("project_id")
            dev["part_export_id"] = dev.get("part_id")
        characters_export.append(d)

    # World Builder (V0.4)
    custom_types = [
        {"name": lt.name, "category": lt.category}
        for lt in db.scalars(select(LocationType).where(LocationType.is_custom.is_(True))).all()
    ]
    loc_rows = list(db.scalars(select(Location).order_by(Location.id.asc())).all())
    locations_export = []
    for l in loc_rows:
        pd = db.scalar(select(PlanetDetails).where(PlanetDetails.location_id == l.id))
        locations_export.append({
            "export_id": l.id,
            "universe_export_id": l.universe_id,
            "parent_export_id": l.parent_location_id,
            "name": l.name,
            "location_type": l.location_type,
            "sort_order": l.sort_order,
            "short_summary": l.short_summary,
            "description": l.description,
            "cover_image_note": l.cover_image_path,
            "physical_characteristics": l.physical_characteristics,
            "environmental_conditions": l.environmental_conditions,
            "climate": l.climate,
            "geography": l.geography,
            "size_dimensions": l.size_dimensions,
            "population": l.population,
            "known_inhabitants": l.known_inhabitants,
            "political_status": l.political_status,
            "current_condition": l.current_condition,
            "historical_notes": l.historical_notes,
            "notes_references": l.notes_references,
            "tags": l.tags,
            "canon_status": l.canon_status,
            "planet_details": world_service._to_planet_details(pd).model_dump(mode="json") if pd else None,
        })

    civ_rows = list(db.scalars(select(Civilization).order_by(Civilization.id.asc())).all())
    civs_export = [
        {
            "export_id": cv.id, "universe_export_id": cv.universe_id,
            "primary_location_export_id": cv.primary_location_id, "name": cv.name,
            "description": cv.description, "origin": cv.origin,
            "species_composition": cv.species_composition, "government_type": cv.government_type,
            "leadership_structure": cv.leadership_structure, "social_hierarchy": cv.social_hierarchy,
            "culture": cv.culture, "traditions": cv.traditions, "customs": cv.customs,
            "language": cv.language, "religion_beliefs": cv.religion_beliefs,
            "technology_level": cv.technology_level, "military_structure": cv.military_structure,
            "economy": cv.economy, "political_ideology": cv.political_ideology,
            "historical_background": cv.historical_background,
            "major_achievements": cv.major_achievements, "major_conflicts": cv.major_conflicts,
            "current_condition": cv.current_condition, "status": cv.status,
            "tags": cv.tags, "cover_image_note": cv.cover_image_path, "canon_status": cv.canon_status,
        }
        for cv in civ_rows
    ]

    sp_rows = list(db.scalars(select(Species).order_by(Species.id.asc())).all())
    species_export = [
        {
            "export_id": sp.id, "universe_export_id": sp.universe_id,
            "homeworld_export_id": sp.homeworld_id, "name": sp.name, "alt_names": sp.alt_names,
            "classification": sp.classification, "description": sp.description, "origin": sp.origin,
            "physical_characteristics": sp.physical_characteristics,
            "biological_characteristics": sp.biological_characteristics,
            "lifespan": sp.lifespan, "reproduction_method": sp.reproduction_method,
            "abilities": sp.abilities, "weaknesses": sp.weaknesses,
            "intelligence_characteristics": sp.intelligence_characteristics,
            "behaviour": sp.behaviour, "culture": sp.culture,
            "evolutionary_history": sp.evolutionary_history, "population_info": sp.population_info,
            "status": sp.status, "tags": sp.tags, "image_note": sp.image_path,
            "additional_notes": sp.additional_notes, "canon_status": sp.canon_status,
        }
        for sp in sp_rows
    ]

    world_links = {
        "location_civilizations": [
            {"location_export_id": x.location_id, "civilization_export_id": x.civilization_id, "notes": x.notes}
            for x in db.scalars(select(LocationCivilization)).all()
        ],
        "location_species": [
            {"location_export_id": x.location_id, "species_export_id": x.species_id, "notes": x.notes}
            for x in db.scalars(select(LocationSpecies)).all()
        ],
        "character_locations": [
            {"character_export_id": x.character_id, "location_export_id": x.location_id, "relation_type": x.relation_type, "notes": x.notes}
            for x in db.scalars(select(CharacterLocation)).all()
        ],
        "character_species": [
            {"character_export_id": x.character_id, "species_export_id": x.species_id, "notes": x.notes}
            for x in db.scalars(select(CharacterSpecies)).all()
        ],
        "character_civilizations": [
            {"character_export_id": x.character_id, "civilization_export_id": x.civilization_id, "role_note": x.role_note}
            for x in db.scalars(select(CharacterCivilization)).all()
        ],
    }

    maps_export = [
        {
            "location_export_id": m.location_id, "title": m.title, "map_type": m.map_type,
            "image_note": m.image_path, "notes": m.notes,
            "markers": [
                {"label": mk.label, "x_percent": mk.x_percent, "y_percent": mk.y_percent, "linked_location_export_id": mk.linked_location_id, "notes": mk.notes}
                for mk in db.scalars(select(MapMarker).where(MapMarker.map_id == m.id)).all()
            ],
        }
        for m in db.scalars(select(MapAsset)).all()
    ]

    # Lore Database (V0.5)
    lore_cats_export = [
        {
            "name": lc.name, "description": lc.description, "is_custom": lc.is_custom,
            "field_definitions": json.loads(lc.field_definitions_json or "[]"),
        }
        for lc in db.scalars(select(LoreCategory).where(LoreCategory.is_custom.is_(True))).all()
    ]
    lore_entries_export = []
    for le in db.scalars(select(LoreEntry).order_by(LoreEntry.id.asc())).all():
        refs = [
            {
                "source_type": rf.source_type, "source_record_id": rf.source_record_id,
                "reference_label": rf.reference_label, "excerpt_notes": rf.excerpt_notes,
                "canon_status": rf.canon_status,
            }
            for rf in db.scalars(select(LoreReference).where(LoreReference.lore_id == le.id)).all()
        ]
        vers = [
            {
                "version_number": v.version_number,
                "snapshot": json.loads(v.snapshot_json or "{}"),
                "change_reason": v.change_reason,
            }
            for v in db.scalars(select(LoreVersion).where(LoreVersion.lore_id == le.id).order_by(LoreVersion.version_number.asc())).all()
        ]
        assocs = [
            {"entity_type": a.entity_type, "entity_id": a.entity_id, "role_note": a.role_note}
            for a in db.scalars(select(LoreEntityAssociation).where(LoreEntityAssociation.lore_id == le.id)).all()
        ]
        ah = [
            {"owner_label": h.owner_label, "location_label": h.location_label, "era_reference": h.era_reference, "notes": h.notes}
            for h in db.scalars(select(ArtifactHistoryEvent).where(ArtifactHistoryEvent.lore_id == le.id)).all()
        ]
        lore_entries_export.append({
            "export_id": le.id, "universe_export_id": le.universe_id,
            "category": le.category, "is_custom_category": le.is_custom_category,
            "name": le.name, "short_summary": le.short_summary, "description": le.description,
            "origin": le.origin, "history": le.history, "tags": le.tags,
            "canon_status": le.canon_status, "canon_change_reason": le.canon_change_reason,
            "references_notes": le.references_notes,
            "details": json.loads(le.details_json or "{}"),
            "rule_scope": le.rule_scope, "rule_exceptions": le.rule_exceptions,
            "rule_conflicts_note": le.rule_conflicts_note, "version_number": le.version_number,
            "references": refs, "versions": vers, "associations": assocs, "artifact_history": ah,
        })
    lore_rels_export = [
        {
            "source_export_id": r.source_lore_id, "target_export_id": r.target_lore_id,
            "relation_type": r.relation_type, "notes": r.notes,
        }
        for r in db.scalars(select(LoreRelationship)).all()
    ]

    # Relationships & Bloodlines (V0.6)
    rel_types_export = [
        {
            "name": rt.name, "reverse_name": rt.reverse_name, "category": rt.category,
            "is_bidirectional": rt.is_bidirectional, "is_ancestry": rt.is_ancestry,
        }
        for rt in db.scalars(select(RelationshipType).where(RelationshipType.is_custom.is_(True))).all()
    ]
    char_rels_export = []
    for cr in db.scalars(select(CharacterRelationship).order_by(CharacterRelationship.id.asc())).all():
        hist = [
            {
                "title": h.title, "description": h.description,
                "state_before": h.state_before, "state_after": h.state_after,
                "project_export_id": h.project_id, "timeline_reference": h.timeline_reference,
            }
            for h in db.scalars(select(RelationshipHistory).where(RelationshipHistory.relationship_id == cr.id).order_by(RelationshipHistory.id.asc())).all()
        ]
        char_rels_export.append({
            "export_id": cr.id,
            "universe_export_id": cr.universe_id,
            "source_character_export_id": cr.source_character_id,
            "target_character_export_id": cr.target_character_id,
            "relationship_type": cr.relationship_type,
            "reverse_label": cr.reverse_label,
            "category": cr.category,
            "is_mutual": cr.is_mutual,
            "is_ancestry": cr.is_ancestry,
            "lineage_kind": cr.lineage_kind,
            "status": cr.status,
            "importance": cr.importance,
            "description": cr.description,
            "start_ref": cr.start_ref,
            "end_ref": cr.end_ref,
            "faction_lore_export_id": cr.faction_lore_id,
            "canon_status": cr.canon_status,
            "notes": cr.notes,
            "history": hist,
        })

    traits_export = [
        {
            "export_id": tr.id,
            "universe_export_id": tr.universe_id,
            "name": tr.name,
            "category": tr.category,
            "description": tr.description,
            "origin": tr.origin,
            "inheritance_conditions": tr.inheritance_conditions,
            "known_exceptions": tr.known_exceptions,
            "linked_lore_export_id": tr.linked_lore_id,
            "canon_status": tr.canon_status,
            "notes": tr.notes,
        }
        for tr in db.scalars(select(InheritedTrait).order_by(InheritedTrait.id.asc())).all()
    ]

    bloodlines_export = []
    for bl in db.scalars(select(Bloodline).order_by(Bloodline.id.asc())).all():
        branches = [
            {
                "export_id": br.id,
                "parent_branch_export_id": br.parent_branch_id,
                "founding_character_export_id": br.founding_character_id,
                "primary_location_export_id": br.primary_location_id,
                "name": br.name, "origin": br.origin, "description": br.description,
                "historical_background": br.historical_background,
                "distinguishing_traits": br.distinguishing_traits,
                "status": br.status, "notes": br.notes,
            }
            for br in db.scalars(select(BloodlineBranch).where(BloodlineBranch.bloodline_id == bl.id).order_by(BloodlineBranch.id.asc())).all()
        ]
        members = [
            {
                "character_export_id": m.character_id,
                "branch_export_id": m.branch_id,
                "lineage_type": m.lineage_type,
                "generation_label": m.generation_label,
                "is_confirmed": m.is_confirmed,
                "notes": m.notes,
            }
            for m in db.scalars(select(BloodlineMembership).where(BloodlineMembership.bloodline_id == bl.id)).all()
        ]
        bl_traits = [
            {
                "trait_export_id": bt.trait_id,
                "branch_export_id": bt.branch_id,
                "notes": bt.notes,
            }
            for bt in db.scalars(select(BloodlineTrait).where(BloodlineTrait.bloodline_id == bl.id)).all()
        ]
        events = [
            {
                "branch_export_id": ev.branch_id,
                "event_type": ev.event_type, "name": ev.name, "description": ev.description,
                "location_export_id": ev.location_id, "timeline_reference": ev.timeline_reference,
                "status_before": ev.status_before, "status_after": ev.status_after,
                "relevant_character_export_ids": json.loads(ev.relevant_character_ids_json or "[]"),
                "lore_refs": json.loads(ev.lore_refs_json or "[]"),
                "notes": ev.notes,
            }
            for ev in db.scalars(select(BloodlineHistoricalEvent).where(BloodlineHistoricalEvent.bloodline_id == bl.id).order_by(BloodlineHistoricalEvent.id.asc())).all()
        ]
        bloodlines_export.append({
            "export_id": bl.id, "universe_export_id": bl.universe_id,
            "name": bl.name, "alt_names": bl.alt_names, "description": bl.description,
            "origin": bl.origin, "founding_ancestor_export_id": bl.founding_ancestor_id,
            "primary_location_export_id": bl.primary_location_id,
            "civilization_export_id": bl.civilization_id,
            "species_export_id": bl.species_id,
            "historical_background": bl.historical_background,
            "special_characteristics": bl.special_characteristics,
            "political_significance": bl.political_significance,
            "status": bl.status, "canon_status": bl.canon_status,
            "tags": bl.tags, "notes": bl.notes,
            "branches": branches, "memberships": members, "traits": bl_traits, "events": events,
        })

    trait_expr_export = [
        {
            "character_export_id": ex.character_id,
            "trait_export_id": ex.trait_id,
            "bloodline_export_id": ex.bloodline_id,
            "expression_status": ex.expression_status,
            "notes": ex.notes,
        }
        for ex in db.scalars(select(CharacterTraitExpression)).all()
    ]

    # Timeline & Temporal Canon (V0.7)
    time_systems_export = [
        {
            "export_id": ts.id, "universe_export_id": ts.universe_id,
            "parent_export_id": ts.parent_time_system_id,
            "scope_entity_type": ts.scope_entity_type, "scope_entity_id": ts.scope_entity_id,
            "name": ts.name, "description": ts.description, "calendar_name": ts.calendar_name,
            "calendar_type": ts.calendar_type, "is_complete": ts.is_complete,
            "year_length_note": ts.year_length_note, "day_length_note": ts.day_length_note,
            "months": json.loads(ts.months_json or "[]"),
            "epoch_reference": ts.epoch_reference, "date_format_pattern": ts.date_format_pattern,
            "canon_status": ts.canon_status, "notes": ts.notes,
            "units": [
                {"name": u.name, "plural_name": u.plural_name, "symbol": u.symbol,
                 "order_index": u.order_index, "units_per_parent": u.units_per_parent,
                 "parent_unit_name": u.parent_unit_name, "notes": u.notes}
                for u in db.scalars(select(TimeUnit).where(TimeUnit.time_system_id == ts.id)).all()
            ],
        }
        for ts in db.scalars(select(TimeSystem).order_by(TimeSystem.id.asc())).all()
    ]
    time_convs_export = [
        {
            "source_export_id": c.source_time_system_id, "target_export_id": c.target_time_system_id,
            "source_quantity": c.source_quantity, "source_unit": c.source_unit,
            "target_quantity": c.target_quantity, "target_unit": c.target_unit,
            "direction_mode": c.direction_mode, "conversion_type": c.conversion_type,
            "temporal_condition": c.temporal_condition, "location_export_id": c.location_id,
            "validity_period": c.validity_period, "condition_rules": c.condition_rules,
            "exceptions": c.exceptions, "is_ambiguous": c.is_ambiguous,
            "canon_status": c.canon_status, "notes": c.notes,
        }
        for c in db.scalars(select(TimeConversion).order_by(TimeConversion.id.asc())).all()
    ]
    timelines_export = [
        {
            "export_id": tl.id, "universe_export_id": tl.universe_id,
            "parent_export_id": tl.parent_timeline_id,
            "primary_time_system_export_id": tl.primary_time_system_id,
            "branch_origin_event_export_id": tl.branch_origin_event_id,
            "name": tl.name, "timeline_type": tl.timeline_type, "description": tl.description,
            "status": tl.status, "branch_origin_note": tl.branch_origin_note,
            "canon_status": tl.canon_status, "tags": tl.tags, "notes": tl.notes,
        }
        for tl in db.scalars(select(Timeline).order_by(Timeline.id.asc())).all()
    ]
    events_export = []
    for ev in db.scalars(select(Event).order_by(Event.id.asc())).all():
        events_export.append({
            "export_id": ev.id, "universe_export_id": ev.universe_id,
            "series_export_id": ev.series_id, "project_export_id": ev.project_id,
            "part_export_id": ev.part_id, "primary_time_system_export_id": ev.primary_time_system_id,
            "name": ev.name, "description": ev.description, "category": ev.category,
            "importance": ev.importance, "status": ev.status, "canon_status": ev.canon_status,
            "duration_type": ev.duration_type, "duration_note": ev.duration_note,
            "repetition_rule": ev.repetition_rule, "date_precision": ev.date_precision,
            "primary_date_label": ev.primary_date_label, "sort_order_num": ev.sort_order_num,
            "earliest_date_label": ev.earliest_date_label, "latest_date_label": ev.latest_date_label,
            "estimated_date_label": ev.estimated_date_label, "confidence_level": ev.confidence_level,
            "uncertainty_notes": ev.uncertainty_notes, "is_temporal_anomaly": ev.is_temporal_anomaly,
            "tags": ev.tags, "notes": ev.notes,
            "timeline_export_ids": list(db.scalars(select(TimelineEvent.timeline_id).where(TimelineEvent.event_id == ev.id)).all()),
            "timestamps": [
                {"time_system_export_id": t.time_system_id, "clock_role": t.clock_role,
                 "character_export_id": t.character_id, "location_export_id": t.location_id,
                 "date_label": t.date_label, "end_date_label": t.end_date_label,
                 "elapsed_label": t.elapsed_label, "precision": t.precision,
                 "source_label": t.source_label, "is_disputed": t.is_disputed,
                 "is_primary_display": t.is_primary_display, "notes": t.notes}
                for t in db.scalars(select(EventTimestamp).where(EventTimestamp.event_id == ev.id)).all()
            ],
            "participants": [
                {"entity_type": p.entity_type, "entity_id": p.entity_id, "role": p.role,
                 "custom_role_note": p.custom_role_note, "notes": p.notes}
                for p in db.scalars(select(EventParticipant).where(EventParticipant.event_id == ev.id)).all()
            ],
            "sources": [
                {"source_type": s.source_type, "source_record_id": s.source_record_id,
                 "source_label": s.source_label, "proposed_date_label": s.proposed_date_label,
                 "reliability_note": s.reliability_note, "canon_status": s.canon_status,
                 "excerpt_notes": s.excerpt_notes}
                for s in db.scalars(select(ChronologySource).where(ChronologySource.event_id == ev.id)).all()
            ],
        })
    ev_rels_export = [
        {"source_export_id": r.source_event_id, "target_export_id": r.target_event_id,
         "relation_type": r.relation_type, "canon_status": r.canon_status, "notes": r.notes}
        for r in db.scalars(select(EventRelationship)).all()
    ]
    exp_time_export = [
        {"character_export_id": e.character_id, "birth_date_label": e.birth_date_label,
         "birth_time_system_export_id": e.birth_time_system_id,
         "chronological_age_label": e.chronological_age_label,
         "subjective_age_label": e.subjective_age_label,
         "current_story_age_label": e.current_story_age_label,
         "time_in_other_dimensions": e.time_in_other_dimensions,
         "time_in_stasis": e.time_in_stasis, "temporal_anomaly_delta": e.temporal_anomaly_delta,
         "known_absences": e.known_absences, "is_unknown_age": e.is_unknown_age,
         "is_estimated": e.is_estimated, "calculation_basis": e.calculation_basis,
         "author_override_note": e.author_override_note}
        for e in db.scalars(select(CharacterExperiencedTime)).all()
    ]
    knowledge_export = [
        {"character_export_id": k.character_id, "event_export_id": k.event_id,
         "information_title": k.information_title, "learned_date_label": k.learned_date_label,
         "time_system_export_id": k.time_system_id, "how_learned": k.how_learned,
         "informed_by_character_export_id": k.informed_by_character_id,
         "informed_by_label": k.informed_by_label, "is_accurate": k.is_accurate,
         "completeness": k.completeness, "character_belief": k.character_belief,
         "was_later_corrected": k.was_later_corrected, "correction_note": k.correction_note,
         "evidence_source": k.evidence_source, "notes": k.notes}
        for k in db.scalars(select(CharacterKnowledgeRecord)).all()
    ]

    # Story & Chapter Manager (V0.8)
    templates_export = [
        {"name": t.name, "description": t.description, "sections": json.loads(t.sections_json or "[]")}
        for t in db.scalars(select(TreatmentTemplate)).all()
    ]
    chapters_export = []
    for ch in db.scalars(select(Chapter).order_by(Chapter.project_id.asc(), Chapter.chapter_number.asc())).all():
        cc = db.scalar(select(ChapterContent).where(ChapterContent.chapter_id == ch.id))
        ct = db.scalar(select(ChapterTreatment).where(ChapterTreatment.chapter_id == ch.id))
        scenes_ex = [
            {
                "scene_number": s.scene_number, "title": s.title, "summary": s.summary,
                "purpose": s.purpose, "location_export_id": s.location_id, "event_export_id": s.event_id,
                "time_system_export_id": s.time_system_id, "time_label": s.time_label,
                "chronology_type": s.chronology_type, "pov_character_export_id": s.pov_character_id,
                "narrative_perspective": s.narrative_perspective, "tense": s.tense,
                "narrator_label": s.narrator_label, "tone": s.tone, "status": s.status,
                "draft_html": s.draft_html, "draft_text": s.draft_text, "word_count": s.word_count,
                "notes": s.notes,
            }
            for s in db.scalars(select(Scene).where(Scene.chapter_id == ch.id).order_by(Scene.scene_number.asc())).all()
        ]
        revs_ex = [
            {
                "revision_number": rv.revision_number, "revision_label": rv.revision_label,
                "is_alternate_draft": rv.is_alternate_draft, "content_html": rv.content_html,
                "content_text": rv.content_text, "word_count": rv.word_count,
                "revision_notes": rv.revision_notes,
            }
            for rv in db.scalars(select(StoryRevision).where(StoryRevision.scope_type == "chapter", StoryRevision.scope_id == ch.id)).all()
        ]
        chapters_export.append({
            "export_id": ch.id, "project_export_id": ch.project_id, "part_export_id": ch.part_id,
            "chapter_code": ch.chapter_code, "title": ch.title, "chapter_number": ch.chapter_number,
            "reading_order_num": ch.reading_order_num, "description": ch.description, "summary": ch.summary,
            "status": ch.status, "importance": ch.importance, "canon_status": ch.canon_status,
            "tags": ch.tags, "word_count": ch.word_count, "char_count": ch.char_count,
            "pov_mode": ch.pov_mode, "narrative_perspective": ch.narrative_perspective,
            "tense": ch.tense, "narrator_label": ch.narrator_label, "tone": ch.tone,
            "primary_character_export_id": ch.primary_character_id,
            "timeline_export_id": ch.timeline_id, "chronology_label": ch.chronology_label,
            "narrative_type": ch.narrative_type, "is_nonlinear": ch.is_nonlinear,
            "content": {
                "synopsis": cc.synopsis if cc else "", "prose_html": cc.prose_html if cc else "",
                "prose_text": cc.prose_text if cc else "", "author_notes": cc.author_notes if cc else "",
                "continuity_notes": cc.continuity_notes if cc else "", "revision_notes": cc.revision_notes if cc else "",
            },
            "treatment": {
                "template_name": ct.template_name if ct else "Standard Treatment",
                "one_paragraph_outline": ct.one_paragraph_outline if ct else "",
                "detailed_treatment": ct.detailed_treatment if ct else "",
                "scene_by_scene_treatment": ct.scene_by_scene_treatment if ct else "",
                "character_focus_treatment": ct.character_focus_treatment if ct else "",
                "plot_focus_treatment": ct.plot_focus_treatment if ct else "",
                "conflict_resolution": ct.conflict_resolution if ct else "",
                "objectives": ct.objectives if ct else "", "setup_payoff": ct.setup_payoff if ct else "",
                "foreshadowing": ct.foreshadowing if ct else "", "revelations": ct.revelations if ct else "",
                "emotional_progression": ct.emotional_progression if ct else "",
                "consequences": ct.consequences if ct else "",
            },
            "scenes": scenes_ex, "revisions": revs_ex,
        })

    return ExportDataPayload(
        format=EXPORT_FORMAT,
        schema_version=EXPORT_SCHEMA_VERSION,
        app_version=config.APP_VERSION,
        exported_at=utc_now(),
        universes=universe_export,
        series=series_export,
        projects=project_export,
        parts=part_export,
        characters=characters_export,
        location_types=custom_types,
        locations=locations_export,
        civilizations=civs_export,
        species=species_export,
        world_links=world_links,
        maps=maps_export,
        lore_categories=lore_cats_export,
        lore_entries=lore_entries_export,
        lore_relationships=lore_rels_export,
        relationship_types=rel_types_export,
        character_relationships=char_rels_export,
        bloodlines=bloodlines_export,
        inherited_traits=traits_export,
        character_trait_expressions=trait_expr_export,
        time_systems=time_systems_export,
        time_conversions=time_convs_export,
        timelines=timelines_export,
        events=events_export,
        event_relationships=ev_rels_export,
        character_experienced_time=exp_time_export,
        character_knowledge_records=knowledge_export,
        chapters=chapters_export,
        treatment_templates=templates_export,
        plot_threads=[
            {"universe_export_id": pt.universe_id, "name": pt.name, "description": pt.description,
             "category": pt.category, "importance": pt.importance, "status": pt.status,
             "first_introduction": pt.first_introduction, "expected_payoff": pt.expected_payoff,
             "actual_resolution": pt.actual_resolution, "notes": pt.notes}
            for pt in db.scalars(select(PlotThread)).all()
        ],
        continuity_issues=[
            {"fingerprint": i.fingerprint, "category": i.category, "rule_code": i.rule_code,
             "title": i.title, "explanation": i.explanation, "severity": i.severity,
             "confidence": i.confidence, "status": i.status,
             "intentional_explanation": i.intentional_explanation, "investigation_notes": i.investigation_notes}
            for i in db.scalars(select(ContinuityIssue)).all()
        ],
        settings={"theme": settings.theme},
    )


def _unique_label(base: str, existing_lower: set[str], suffix: str = " (Imported)") -> str:
    candidate = f"{base}{suffix}"
    counter = 2
    while candidate.lower() in existing_lower:
        candidate = f"{base} (Imported {counter})"
        counter += 1
    return candidate


def _parse_optional_date(raw: Any) -> date | None:
    if not raw or not isinstance(raw, str):
        return None
    try:
        return date.fromisoformat(raw[:10])
    except ValueError:
        return None


def _validate_import_payload(payload: dict[str, Any]):
    if not isinstance(payload, dict):
        raise ValueError("Import file must contain a JSON object.")
    fmt = payload.get("format")
    if fmt is not None and fmt != EXPORT_FORMAT:
        raise ValueError(f"Unsupported export format '{fmt}'. Expected '{EXPORT_FORMAT}'.")

    schema_version = payload.get("schema_version", 1)
    if not isinstance(schema_version, int) or schema_version < 1 or schema_version > EXPORT_SCHEMA_VERSION:
        raise ValueError(f"Unsupported schema version: {schema_version}.")

    universes = payload.get("universes")
    projects = payload.get("projects")
    series = payload.get("series", [])
    parts = payload.get("parts", [])
    characters = payload.get("characters", [])

    if not isinstance(universes, list) or not isinstance(projects, list):
        raise ValueError("JSON file must contain 'universes' and 'projects' lists.")
    if not isinstance(series, list) or not isinstance(parts, list) or not isinstance(characters, list):
        raise ValueError("'series', 'parts', and 'characters' must be lists when present.")

    for idx, item in enumerate(universes):
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip():
            raise ValueError(f"Universe entry #{idx + 1} is missing a valid 'name'.")
    for idx, item in enumerate(series):
        if not isinstance(item, dict) or not isinstance(item.get("name"), str) or not item["name"].strip():
            raise ValueError(f"Series entry #{idx + 1} is missing a valid 'name'.")
        if item.get("status", "Planning") not in config.SUPPORTED_SERIES_STATUSES:
            raise ValueError(f"Series entry #{idx + 1} has invalid status '{item.get('status')}'.")
    for idx, item in enumerate(projects):
        if not isinstance(item, dict) or not isinstance(item.get("title"), str) or not item["title"].strip():
            raise ValueError(f"Project entry #{idx + 1} is missing a valid 'title'.")
        if item.get("project_type", "Novel") not in config.SUPPORTED_PROJECT_TYPES:
            raise ValueError(f"Project entry #{idx + 1} has invalid project_type '{item.get('project_type')}'.")
        if item.get("status", "Planning") not in config.SUPPORTED_PROJECT_STATUSES:
            raise ValueError(f"Project entry #{idx + 1} has invalid status '{item.get('status')}'.")
    for idx, item in enumerate(parts):
        if not isinstance(item, dict) or not isinstance(item.get("title"), str) or not item["title"].strip():
            raise ValueError(f"Part entry #{idx + 1} is missing a valid 'title'.")
        if item.get("status", "Planning") not in config.SUPPORTED_PART_STATUSES:
            raise ValueError(f"Part entry #{idx + 1} has invalid status '{item.get('status')}'.")
    for idx, item in enumerate(characters):
        if not isinstance(item, dict) or not isinstance(item.get("full_name"), str) or not item["full_name"].strip():
            raise ValueError(f"Character entry #{idx + 1} is missing a valid 'full_name'.")

    theme = None
    settings_obj = payload.get("settings")
    if isinstance(settings_obj, dict) and settings_obj.get("theme") in config.SUPPORTED_THEMES:
        theme = settings_obj["theme"]

    return schema_version, universes, series, projects, parts, characters, theme


def import_data(db: Session, request: ImportRequest) -> ImportSummary:
    schema_version, raw_universes, raw_series, raw_projects, raw_parts, raw_characters, imported_theme = (
        _validate_import_payload(request.payload)
    )
    now = utc_now()
    warnings: list[str] = []

    if schema_version == 1 and not raw_series and not raw_parts and not raw_characters:
        warnings.append("Detected V0.1 export format; imported universes and projects as standalone projects.")
    elif schema_version == 2 and not raw_characters:
        warnings.append("Detected V0.2 export format; imported hierarchy cleanly without character records.")

    # 1. Universes
    existing_universes = list(db.scalars(select(Universe)).all())
    universes_by_name = {u.name.lower(): u for u in existing_universes}
    existing_uni_names = set(universes_by_name.keys())
    uni_export_map: dict[Any, Universe] = {}
    u_imp = u_skip = u_ren = 0

    for item in raw_universes:
        raw_name = item["name"].strip()
        exp_id = item.get("export_id", item.get("id"))
        key = raw_name.lower()
        if key in universes_by_name:
            if request.duplicate_strategy == "skip":
                u_skip += 1
                if exp_id is not None:
                    uni_export_map[exp_id] = universes_by_name[key]
                continue
            final_name = _unique_label(raw_name, existing_uni_names)
            u_ren += 1
        else:
            final_name = raw_name
        u = Universe(name=final_name, description=(item.get("description") or "").strip(), created_at=now, updated_at=now)
        db.add(u)
        db.flush()
        universes_by_name.setdefault(final_name.lower(), u)
        existing_uni_names.add(final_name.lower())
        if exp_id is not None:
            uni_export_map[exp_id] = u
        u_imp += 1

    # 2. Series
    existing_series = list(db.scalars(select(Series)).all())
    series_by_uni: dict[int, dict[str, Series]] = {}
    for s in existing_series:
        series_by_uni.setdefault(s.universe_id, {})[s.name.lower()] = s
    series_export_map: dict[Any, Series] = {}
    s_imp = s_skip = s_ren = 0

    for item in raw_series:
        raw_name = item["name"].strip()
        exp_id = item.get("export_id", item.get("id"))
        exp_uid = item.get("universe_export_id", item.get("universe_id"))
        exp_uname = item.get("universe_name")
        target_uni = uni_export_map.get(exp_uid) if exp_uid is not None else None
        if target_uni is None and isinstance(exp_uname, str):
            target_uni = universes_by_name.get(exp_uname.strip().lower())
        if target_uni is None:
            warnings.append(f"Skipped series '{raw_name}' because its parent universe was not found.")
            s_skip += 1
            continue
        uni_map = series_by_uni.setdefault(target_uni.id, {})
        key = raw_name.lower()
        if key in uni_map:
            if request.duplicate_strategy == "skip":
                s_skip += 1
                if exp_id is not None:
                    series_export_map[exp_id] = uni_map[key]
                continue
            final_name = _unique_label(raw_name, set(uni_map.keys()))
            s_ren += 1
        else:
            final_name = raw_name
        order_val = item.get("series_order") if isinstance(item.get("series_order"), int) and item.get("series_order") >= 1 else len(uni_map) + 1
        ns = Series(
            universe_id=target_uni.id, name=final_name,
            description=(item.get("description") or "").strip(),
            series_order=order_val, status=item.get("status", "Planning"),
            created_at=now, updated_at=now,
        )
        db.add(ns)
        db.flush()
        uni_map[final_name.lower()] = ns
        if exp_id is not None:
            series_export_map[exp_id] = ns
        s_imp += 1

    # 3. Projects / Books
    existing_projects = list(db.scalars(select(Project)).all())
    proj_by_scope: dict[tuple[int | None, int | None], dict[str, Project]] = {}
    for p in existing_projects:
        proj_by_scope.setdefault((p.universe_id, p.series_id), {})[p.title.lower()] = p
    proj_export_map: dict[Any, Project] = {}
    p_imp = p_skip = p_ren = 0

    for item in raw_projects:
        raw_title = item["title"].strip()
        exp_id = item.get("export_id", item.get("id"))
        exp_uid = item.get("universe_export_id", item.get("universe_id"))
        exp_uname = item.get("universe_name")
        exp_sid = item.get("series_export_id", item.get("series_id"))

        target_series = series_export_map.get(exp_sid) if exp_sid is not None else None
        target_uni = db.get(Universe, target_series.universe_id) if target_series else (
            uni_export_map.get(exp_uid) if exp_uid is not None else None
        )
        if target_uni is None and isinstance(exp_uname, str):
            target_uni = universes_by_name.get(exp_uname.strip().lower())

        scope_key = (target_uni.id if target_uni else None, target_series.id if target_series else None)
        scope_map = proj_by_scope.setdefault(scope_key, {})
        key = raw_title.lower()
        if key in scope_map:
            if request.duplicate_strategy == "skip":
                p_skip += 1
                if exp_id is not None:
                    proj_export_map[exp_id] = scope_map[key]
                continue
            final_title = _unique_label(raw_title, set(scope_map.keys()))
            p_ren += 1
        else:
            final_title = raw_title

        book_num = item.get("book_number") if target_series else None
        if target_series and (not isinstance(book_num, int) or book_num < 1):
            book_num = len(scope_map) + 1

        np = Project(
            title=final_title, description=(item.get("description") or "").strip(),
            universe_id=target_uni.id if target_uni else None,
            series_id=target_series.id if target_series else None,
            book_number=book_num, project_type=item.get("project_type", "Novel"),
            status=item.get("status", "Planning"),
            genre=(item.get("genre") or "").strip(),
            tags=(item.get("tags") or "").strip(),
            start_date=_parse_optional_date(item.get("start_date")),
            target_completion_date=_parse_optional_date(item.get("target_completion_date")),
            created_at=now, updated_at=now,
        )
        db.add(np)
        db.flush()
        scope_map[final_title.lower()] = np
        if exp_id is not None:
            proj_export_map[exp_id] = np
        p_imp += 1

    # 4. Parts
    existing_parts = list(db.scalars(select(Part)).all())
    parts_by_proj: dict[int, dict[str, Part]] = {}
    for pt in existing_parts:
        parts_by_proj.setdefault(pt.project_id, {})[pt.title.lower()] = pt
    part_export_map: dict[Any, Part] = {}
    pt_imp = pt_skip = pt_ren = 0

    for item in raw_parts:
        raw_title = item["title"].strip()
        exp_id = item.get("export_id", item.get("id"))
        exp_pid = item.get("project_export_id", item.get("project_id"))
        target_proj = proj_export_map.get(exp_pid) if exp_pid is not None else None
        if target_proj is None:
            warnings.append(f"Skipped part '{raw_title}' because its parent project could not be resolved.")
            pt_skip += 1
            continue
        pmap = parts_by_proj.setdefault(target_proj.id, {})
        key = raw_title.lower()
        if key in pmap:
            if request.duplicate_strategy == "skip":
                pt_skip += 1
                if exp_id is not None:
                    part_export_map[exp_id] = pmap[key]
                continue
            final_title = _unique_label(raw_title, set(pmap.keys()))
            pt_ren += 1
        else:
            final_title = raw_title
        pnum = item.get("part_number") if isinstance(item.get("part_number"), int) and item.get("part_number") >= 1 else len(pmap) + 1
        npt = Part(
            project_id=target_proj.id, title=final_title,
            description=(item.get("description") or "").strip(),
            part_number=pnum, status=item.get("status", "Planning"),
            created_at=now, updated_at=now,
        )
        db.add(npt)
        db.flush()
        pmap[final_title.lower()] = npt
        if exp_id is not None:
            part_export_map[exp_id] = npt
        pt_imp += 1

    # 5. Characters (full Studio records)
    existing_chars = list(db.scalars(select(Character)).all())
    chars_by_uni: dict[int | None, set[str]] = {}
    for ch in existing_chars:
        chars_by_uni.setdefault(ch.universe_id, set()).add(ch.full_name.lower())
    c_imp = c_skip = c_ren = 0
    char_export_map: dict[Any, Character] = {}

    for item in raw_characters:
        raw_name = item["full_name"].strip()
        exp_cid = item.get("export_id", item.get("id"))
        exp_uid = item.get("universe_export_id", item.get("universe_id"))
        exp_uname = item.get("universe_name")
        target_uni = uni_export_map.get(exp_uid) if exp_uid is not None else None
        if target_uni is None and isinstance(exp_uname, str):
            target_uni = universes_by_name.get(exp_uname.strip().lower())

        t_uid = target_uni.id if target_uni else None
        name_set = chars_by_uni.setdefault(t_uid, set())
        if raw_name.lower() in name_set:
            if request.duplicate_strategy == "skip":
                c_skip += 1
                existing_ch = db.scalar(select(Character).where(Character.universe_id == t_uid, Character.full_name.ilike(raw_name)))
                if existing_ch and exp_cid is not None:
                    char_export_map[exp_cid] = existing_ch
                continue
            final_name = _unique_label(raw_name, name_set)
            c_ren += 1
        else:
            final_name = raw_name

        nc = Character(
            universe_id=t_uid,
            full_name=final_name,
            first_name=(item.get("first_name") or "").strip(),
            last_name=(item.get("last_name") or "").strip(),
            species=(item.get("species") or "").strip(),
            gender=(item.get("gender") or "").strip(),
            age=(item.get("age") or "").strip(),
            date_of_birth=(item.get("date_of_birth") or "").strip(),
            place_of_birth=(item.get("place_of_birth") or "").strip(),
            original_location=(item.get("original_location") or "").strip(),
            current_location=(item.get("current_location") or "").strip(),
            category=(item.get("category") or "Supporting").strip(),
            original_status=(item.get("original_status") or item.get("status") or "Alive").strip(),
            status=(item.get("status") or "Alive").strip(),
            importance=(item.get("importance") or "Secondary").strip(),
            canon_status=(item.get("canon_status") or "Confirmed").strip(),
            short_description=(item.get("short_description") or "").strip(),
            is_mystery=bool(item.get("is_mystery", False)),
            created_at=now,
            updated_at=now,
        )
        db.add(nc)
        db.flush()
        name_set.add(final_name.lower())
        if exp_cid is not None:
            char_export_map[exp_cid] = nc

        # Sub-sections (1-to-1)
        if isinstance(item.get("appearance"), dict):
            character_service.save_appearance(db, nc.id, AppearanceSchema(**item["appearance"]))
        if isinstance(item.get("personality"), dict):
            character_service.save_personality(db, nc.id, PersonalitySchema(**item["personality"]))
        if isinstance(item.get("psychology"), dict):
            character_service.save_psychology(db, nc.id, PsychologySchema(**item["psychology"]))
        if isinstance(item.get("background"), dict):
            character_service.save_background(db, nc.id, BackgroundSchema(**item["background"]))
        if isinstance(item.get("dialogue_profile"), dict):
            character_service.save_dialogue_profile(db, nc.id, DialogueProfileSchema(**item["dialogue_profile"]))
        if isinstance(item.get("goals"), dict):
            character_service.save_goals(db, nc.id, GoalSchema(**item["goals"]))

        # Child lists
        for al in item.get("aliases", []) or []:
            if isinstance(al, dict) and str(al.get("value", "")).strip():
                db.add(CharacterAlias(
                    character_id=nc.id, alias_type=al.get("alias_type", "Alias"),
                    value=al["value"].strip(), notes=al.get("notes", ""),
                    is_secret=bool(al.get("is_secret", False)), created_at=now,
                ))
        for ab in item.get("abilities", []) or []:
            if isinstance(ab, dict) and str(ab.get("name", "")).strip():
                ab_data = AbilityCreate(**{k: ab[k] for k in AbilityCreate.model_fields if k in ab})
                db.add(CharacterAbility(character_id=nc.id, created_at=now, updated_at=now, **ab_data.model_dump()))
        for sk in item.get("skills", []) or []:
            if isinstance(sk, dict) and str(sk.get("name", "")).strip():
                sk_data = SkillCreate(**{k: sk[k] for k in SkillCreate.model_fields if k in sk})
                db.add(CharacterSkill(character_id=nc.id, created_at=now, updated_at=now, **sk_data.model_dump()))
        for ds in item.get("dialogue_samples", []) or []:
            if isinstance(ds, dict) and str(ds.get("sample_text", "")).strip():
                ds_data = DialogueSampleCreate(**{k: ds[k] for k in DialogueSampleCreate.model_fields if k in ds})
                db.add(CharacterDialogueSample(character_id=nc.id, created_at=now, updated_at=now, **ds_data.model_dump()))
        for dev in item.get("developments", []) or []:
            if isinstance(dev, dict) and str(dev.get("title", "")).strip():
                du = uni_export_map.get(dev.get("universe_export_id"))
                dser = series_export_map.get(dev.get("series_export_id"))
                dpr = proj_export_map.get(dev.get("project_export_id"))
                dpt = part_export_map.get(dev.get("part_export_id"))
                db.add(CharacterDevelopment(
                    character_id=nc.id,
                    entry_type=dev.get("entry_type", "Milestone"),
                    title=dev["title"].strip(),
                    description=dev.get("description", ""),
                    state_layer=dev.get("state_layer", "Historical"),
                    universe_id=du.id if du else None,
                    series_id=dser.id if dser else None,
                    project_id=dpr.id if dpr else None,
                    part_id=dpt.id if dpt else None,
                    timeline_reference=dev.get("timeline_reference", ""),
                    canon_status=dev.get("canon_status", "Confirmed"),
                    created_at=now, updated_at=now,
                ))
        seen_proj_assocs: set[int] = set()
        for assoc in item.get("associations", []) or []:
            if not isinstance(assoc, dict):
                continue
            aser = series_export_map.get(assoc.get("series_export_id"))
            aproj = proj_export_map.get(assoc.get("project_export_id"))
            if aproj is not None:
                if aproj.id in seen_proj_assocs:
                    continue
                seen_proj_assocs.add(aproj.id)
            if aser is None and aproj is None:
                continue
            db.add(CharacterProjectAssociation(
                character_id=nc.id,
                series_id=aser.id if aser else (aproj.series_id if aproj else None),
                project_id=aproj.id if aproj else None,
                role_note=assoc.get("role_note", ""),
                appearance_note=assoc.get("appearance_note", ""),
                created_at=now,
            ))
        c_imp += 1

    # 6. World Builder (V0.4) — custom types, locations, planets, civilizations, species, links
    raw_loc_types = request.payload.get("location_types", []) or []
    for lt in raw_loc_types:
        if isinstance(lt, dict) and str(lt.get("name", "")).strip():
            nm = lt["name"].strip()
            if db.scalar(select(LocationType).where(LocationType.name.ilike(nm))) is None:
                db.add(LocationType(name=nm, category=lt.get("category", "Custom"), is_custom=True, created_at=now))

    raw_locations = request.payload.get("locations", []) or []
    loc_export_map: dict[Any, Location] = {}
    locs_imp = 0
    existing_locs = list(db.scalars(select(Location)).all())
    locs_by_name = {(l.universe_id, l.name.lower()): l for l in existing_locs}

    # First pass: create locations without parent_location_id
    for item in raw_locations:
        if not isinstance(item, dict) or not str(item.get("name", "")).strip():
            continue
        raw_name = item["name"].strip()
        exp_id = item.get("export_id", item.get("id"))
        tu = uni_export_map.get(item.get("universe_export_id"))
        tuid = tu.id if tu else None
        key = (tuid, raw_name.lower())
        if key in locs_by_name and request.duplicate_strategy == "skip":
            if exp_id is not None:
                loc_export_map[exp_id] = locs_by_name[key]
            continue
        final_name = _unique_label(raw_name, {k[1] for k in locs_by_name if k[0] == tuid}) if key in locs_by_name else raw_name
        nl = Location(
            universe_id=tuid, name=final_name,
            location_type=item.get("location_type", "Region"),
            sort_order=item.get("sort_order", 1) if isinstance(item.get("sort_order"), int) else 1,
            short_summary=item.get("short_summary", ""), description=item.get("description", ""),
            physical_characteristics=item.get("physical_characteristics", ""),
            environmental_conditions=item.get("environmental_conditions", ""),
            climate=item.get("climate", ""), geography=item.get("geography", ""),
            size_dimensions=item.get("size_dimensions", ""), population=item.get("population", ""),
            known_inhabitants=item.get("known_inhabitants", ""),
            political_status=item.get("political_status", ""),
            current_condition=item.get("current_condition", ""),
            historical_notes=item.get("historical_notes", ""),
            notes_references=item.get("notes_references", ""),
            tags=item.get("tags", ""), canon_status=item.get("canon_status", "Confirmed"),
            created_at=now, updated_at=now,
        )
        db.add(nl)
        db.flush()
        locs_by_name[(tuid, final_name.lower())] = nl
        if exp_id is not None:
            loc_export_map[exp_id] = nl
        if isinstance(item.get("planet_details"), dict):
            world_service.save_planet_details(db, nl.id, PlanetDetailsSchema(**item["planet_details"]))
        locs_imp += 1

    # Second pass: wire parent_location_id safely
    for item in raw_locations:
        if not isinstance(item, dict):
            continue
        exp_id = item.get("export_id", item.get("id"))
        exp_pid = item.get("parent_export_id")
        if exp_id in loc_export_map and exp_pid in loc_export_map:
            child_obj = loc_export_map[exp_id]
            parent_obj = loc_export_map[exp_pid]
            if child_obj.id != parent_obj.id:
                child_obj.parent_location_id = parent_obj.id

    raw_civs = request.payload.get("civilizations", []) or []
    civ_export_map: dict[Any, Civilization] = {}
    civs_imp = 0
    for item in raw_civs:
        if not isinstance(item, dict) or not str(item.get("name", "")).strip():
            continue
        exp_id = item.get("export_id", item.get("id"))
        tu = uni_export_map.get(item.get("universe_export_id"))
        pl = loc_export_map.get(item.get("primary_location_export_id"))
        raw_name = item["name"].strip()
        existing_c = db.scalar(select(Civilization).where(Civilization.universe_id == (tu.id if tu else None), Civilization.name.ilike(raw_name)))
        if existing_c and request.duplicate_strategy == "skip":
            if exp_id is not None:
                civ_export_map[exp_id] = existing_c
            continue
        ncv = Civilization(
            universe_id=tu.id if tu else None,
            primary_location_id=pl.id if pl else None,
            name=f"{raw_name} (Imported)" if existing_c else raw_name,
            description=item.get("description", ""), origin=item.get("origin", ""),
            species_composition=item.get("species_composition", ""),
            government_type=item.get("government_type", ""),
            leadership_structure=item.get("leadership_structure", ""),
            social_hierarchy=item.get("social_hierarchy", ""),
            culture=item.get("culture", ""), traditions=item.get("traditions", ""),
            customs=item.get("customs", ""), language=item.get("language", ""),
            religion_beliefs=item.get("religion_beliefs", ""),
            technology_level=item.get("technology_level", ""),
            military_structure=item.get("military_structure", ""),
            economy=item.get("economy", ""), political_ideology=item.get("political_ideology", ""),
            historical_background=item.get("historical_background", ""),
            major_achievements=item.get("major_achievements", ""),
            major_conflicts=item.get("major_conflicts", ""),
            current_condition=item.get("current_condition", ""),
            status=item.get("status", "Active"), tags=item.get("tags", ""),
            canon_status=item.get("canon_status", "Confirmed"),
            created_at=now, updated_at=now,
        )
        db.add(ncv)
        db.flush()
        if exp_id is not None:
            civ_export_map[exp_id] = ncv
        civs_imp += 1

    raw_species = request.payload.get("species", []) or []
    sp_export_map: dict[Any, Species] = {}
    sp_imp = 0
    for item in raw_species:
        if not isinstance(item, dict) or not str(item.get("name", "")).strip():
            continue
        exp_id = item.get("export_id", item.get("id"))
        tu = uni_export_map.get(item.get("universe_export_id"))
        hw = loc_export_map.get(item.get("homeworld_export_id"))
        raw_name = item["name"].strip()
        existing_s = db.scalar(select(Species).where(Species.universe_id == (tu.id if tu else None), Species.name.ilike(raw_name)))
        if existing_s and request.duplicate_strategy == "skip":
            if exp_id is not None:
                sp_export_map[exp_id] = existing_s
            continue
        nsp = Species(
            universe_id=tu.id if tu else None,
            homeworld_id=hw.id if hw else None,
            name=f"{raw_name} (Imported)" if existing_s else raw_name,
            alt_names=item.get("alt_names", ""), classification=item.get("classification", ""),
            description=item.get("description", ""), origin=item.get("origin", ""),
            physical_characteristics=item.get("physical_characteristics", ""),
            biological_characteristics=item.get("biological_characteristics", ""),
            lifespan=item.get("lifespan", ""), reproduction_method=item.get("reproduction_method", ""),
            abilities=item.get("abilities", ""), weaknesses=item.get("weaknesses", ""),
            intelligence_characteristics=item.get("intelligence_characteristics", ""),
            behaviour=item.get("behaviour", ""), culture=item.get("culture", ""),
            evolutionary_history=item.get("evolutionary_history", ""),
            population_info=item.get("population_info", ""), status=item.get("status", "Existing"),
            tags=item.get("tags", ""), additional_notes=item.get("additional_notes", ""),
            canon_status=item.get("canon_status", "Confirmed"),
            created_at=now, updated_at=now,
        )
        db.add(nsp)
        db.flush()
        if exp_id is not None:
            sp_export_map[exp_id] = nsp
        sp_imp += 1

    wl = request.payload.get("world_links", {}) or {}
    for lk in wl.get("location_civilizations", []) or []:
        lo = loc_export_map.get(lk.get("location_export_id"))
        co = civ_export_map.get(lk.get("civilization_export_id"))
        if lo and co and not db.scalar(select(LocationCivilization).where(LocationCivilization.location_id == lo.id, LocationCivilization.civilization_id == co.id)):
            db.add(LocationCivilization(location_id=lo.id, civilization_id=co.id, notes=lk.get("notes", ""), created_at=now))
    for lk in wl.get("location_species", []) or []:
        lo = loc_export_map.get(lk.get("location_export_id"))
        so = sp_export_map.get(lk.get("species_export_id"))
        if lo and so and not db.scalar(select(LocationSpecies).where(LocationSpecies.location_id == lo.id, LocationSpecies.species_id == so.id)):
            db.add(LocationSpecies(location_id=lo.id, species_id=so.id, notes=lk.get("notes", ""), created_at=now))
    for lk in wl.get("character_locations", []) or []:
        ch_o = char_export_map.get(lk.get("character_export_id"))
        lo = loc_export_map.get(lk.get("location_export_id"))
        rel = lk.get("relation_type", "Important Location")
        if ch_o and lo and not db.scalar(select(CharacterLocation).where(CharacterLocation.character_id == ch_o.id, CharacterLocation.location_id == lo.id, CharacterLocation.relation_type == rel)):
            db.add(CharacterLocation(character_id=ch_o.id, location_id=lo.id, relation_type=rel, notes=lk.get("notes", ""), created_at=now))
    for lk in wl.get("character_species", []) or []:
        ch_o = char_export_map.get(lk.get("character_export_id"))
        so = sp_export_map.get(lk.get("species_export_id"))
        if ch_o and so and not db.scalar(select(CharacterSpecies).where(CharacterSpecies.character_id == ch_o.id, CharacterSpecies.species_id == so.id)):
            db.add(CharacterSpecies(character_id=ch_o.id, species_id=so.id, notes=lk.get("notes", ""), created_at=now))
    for lk in wl.get("character_civilizations", []) or []:
        ch_o = char_export_map.get(lk.get("character_export_id"))
        co = civ_export_map.get(lk.get("civilization_export_id"))
        if ch_o and co and not db.scalar(select(CharacterCivilization).where(CharacterCivilization.character_id == ch_o.id, CharacterCivilization.civilization_id == co.id)):
            db.add(CharacterCivilization(character_id=ch_o.id, civilization_id=co.id, role_note=lk.get("role_note", ""), created_at=now))

    # 7. Lore Database (V0.5)
    for lc in request.payload.get("lore_categories", []) or []:
        if isinstance(lc, dict) and str(lc.get("name", "")).strip():
            nm = lc["name"].strip()
            if db.scalar(select(LoreCategory).where(LoreCategory.name.ilike(nm))) is None:
                db.add(LoreCategory(
                    name=nm, description=lc.get("description", ""), is_custom=True,
                    field_definitions_json=json.dumps(lc.get("field_definitions", []), ensure_ascii=False),
                    created_at=now,
                ))
    lore_export_map: dict[Any, LoreEntry] = {}
    lore_imp = 0
    for item in request.payload.get("lore_entries", []) or []:
        if not isinstance(item, dict) or not str(item.get("name", "")).strip():
            continue
        exp_id = item.get("export_id", item.get("id"))
        tu = uni_export_map.get(item.get("universe_export_id"))
        tuid = tu.id if tu else None
        raw_name = item["name"].strip()
        existing_l = db.scalar(select(LoreEntry).where(LoreEntry.universe_id == tuid, LoreEntry.name.ilike(raw_name)))
        if existing_l and request.duplicate_strategy == "skip":
            if exp_id is not None:
                lore_export_map[exp_id] = existing_l
            continue
        nl = LoreEntry(
            universe_id=tuid,
            category=item.get("category", "Power System"),
            is_custom_category=bool(item.get("is_custom_category", False)),
            name=f"{raw_name} (Imported)" if existing_l else raw_name,
            short_summary=item.get("short_summary", ""),
            description=item.get("description", ""),
            origin=item.get("origin", ""),
            history=item.get("history", ""),
            tags=item.get("tags", ""),
            canon_status=item.get("canon_status", "Unconfirmed"),
            canon_change_reason=item.get("canon_change_reason", ""),
            references_notes=item.get("references_notes", ""),
            details_json=json.dumps(item.get("details", {}), ensure_ascii=False),
            rule_scope=item.get("rule_scope", ""),
            rule_exceptions=item.get("rule_exceptions", ""),
            rule_conflicts_note=item.get("rule_conflicts_note", ""),
            version_number=item.get("version_number", 1) if isinstance(item.get("version_number"), int) else 1,
            created_at=now, updated_at=now,
        )
        db.add(nl)
        db.flush()
        lore_service._sync_fts(db, nl)
        if exp_id is not None:
            lore_export_map[exp_id] = nl
        for rf in item.get("references", []) or []:
            if isinstance(rf, dict) and str(rf.get("reference_label", "")).strip():
                db.add(LoreReference(
                    lore_id=nl.id, source_type=rf.get("source_type", "Manual"),
                    source_record_id=rf.get("source_record_id"),
                    reference_label=rf["reference_label"], excerpt_notes=rf.get("excerpt_notes", ""),
                    canon_status=rf.get("canon_status", "Unconfirmed"), created_at=now,
                ))
        for v in item.get("versions", []) or []:
            if isinstance(v, dict):
                db.add(LoreVersion(
                    lore_id=nl.id, version_number=v.get("version_number", 1),
                    snapshot_json=json.dumps(v.get("snapshot", {}), ensure_ascii=False),
                    change_reason=v.get("change_reason", ""), created_at=now,
                ))
        for h in item.get("artifact_history", []) or []:
            if isinstance(h, dict):
                db.add(ArtifactHistoryEvent(
                    lore_id=nl.id, owner_label=h.get("owner_label", ""),
                    location_label=h.get("location_label", ""), era_reference=h.get("era_reference", ""),
                    notes=h.get("notes", ""), created_at=now,
                ))
        lore_imp += 1

    for r in request.payload.get("lore_relationships", []) or []:
        so = lore_export_map.get(r.get("source_export_id"))
        to = lore_export_map.get(r.get("target_export_id"))
        rt = r.get("relation_type", "Related To")
        if so and to and so.id != to.id and not db.scalar(select(LoreRelationship).where(LoreRelationship.source_lore_id == so.id, LoreRelationship.target_lore_id == to.id, LoreRelationship.relation_type == rt)):
            db.add(LoreRelationship(source_lore_id=so.id, target_lore_id=to.id, relation_type=rt, notes=r.get("notes", ""), created_at=now))

    # 8. Relationships & Bloodlines (V0.6)
    rels_imp = bls_imp = traits_imp = 0
    for rt_item in request.payload.get("relationship_types", []) or []:
        if isinstance(rt_item, dict) and str(rt_item.get("name", "")).strip():
            nm = rt_item["name"].strip()
            if db.scalar(select(RelationshipType).where(RelationshipType.name.ilike(nm))) is None:
                db.add(RelationshipType(
                    name=nm, reverse_name=rt_item.get("reverse_name", nm),
                    category=rt_item.get("category", "Custom"),
                    is_bidirectional=bool(rt_item.get("is_bidirectional", True)),
                    is_ancestry=bool(rt_item.get("is_ancestry", False)),
                    is_custom=True, created_at=now,
                ))

    for cr_item in request.payload.get("character_relationships", []) or []:
        if not isinstance(cr_item, dict):
            continue
        sc = char_export_map.get(cr_item.get("source_character_export_id"))
        tc = char_export_map.get(cr_item.get("target_character_export_id"))
        if not sc or not tc or sc.id == tc.id:
            continue
        rtype = str(cr_item.get("relationship_type", "")).strip()
        if not rtype:
            continue
        dup = db.scalar(select(CharacterRelationship).where(
            CharacterRelationship.source_character_id == sc.id,
            CharacterRelationship.target_character_id == tc.id,
            CharacterRelationship.relationship_type.ilike(rtype),
        ))
        if dup:
            continue
        fl = lore_export_map.get(cr_item.get("faction_lore_export_id"))
        tu = uni_export_map.get(cr_item.get("universe_export_id"))
        ncr = CharacterRelationship(
            universe_id=tu.id if tu else sc.universe_id,
            source_character_id=sc.id,
            target_character_id=tc.id,
            relationship_type=rtype,
            reverse_label=cr_item.get("reverse_label", rtype),
            category=cr_item.get("category", "Social"),
            is_mutual=bool(cr_item.get("is_mutual", False)),
            is_ancestry=bool(cr_item.get("is_ancestry", False)),
            lineage_kind=cr_item.get("lineage_kind", ""),
            status=cr_item.get("status", "Active"),
            importance=cr_item.get("importance", "Secondary"),
            description=cr_item.get("description", ""),
            start_ref=cr_item.get("start_ref", ""),
            end_ref=cr_item.get("end_ref", ""),
            faction_lore_id=fl.id if fl else None,
            canon_status=cr_item.get("canon_status", "Confirmed Canon"),
            notes=cr_item.get("notes", ""),
            created_at=now, updated_at=now,
        )
        db.add(ncr)
        db.flush()
        for h in cr_item.get("history", []) or []:
            if isinstance(h, dict) and str(h.get("title", "")).strip():
                pr = proj_export_map.get(h.get("project_export_id"))
                db.add(RelationshipHistory(
                    relationship_id=ncr.id, title=h["title"].strip(),
                    description=h.get("description", ""),
                    state_before=h.get("state_before", ""), state_after=h.get("state_after", ""),
                    project_id=pr.id if pr else None,
                    timeline_reference=h.get("timeline_reference", ""),
                    created_at=now,
                ))
        rels_imp += 1

    trait_export_map: dict[Any, InheritedTrait] = {}
    for tr_item in request.payload.get("inherited_traits", []) or []:
        if not isinstance(tr_item, dict) or not str(tr_item.get("name", "")).strip():
            continue
        exp_id = tr_item.get("export_id", tr_item.get("id"))
        tu = uni_export_map.get(tr_item.get("universe_export_id"))
        tuid = tu.id if tu else None
        raw_name = tr_item["name"].strip()
        existing_tr = db.scalar(select(InheritedTrait).where(InheritedTrait.universe_id == tuid, InheritedTrait.name.ilike(raw_name)))
        if existing_tr and request.duplicate_strategy == "skip":
            if exp_id is not None:
                trait_export_map[exp_id] = existing_tr
            continue
        ll = lore_export_map.get(tr_item.get("linked_lore_export_id"))
        ntr = InheritedTrait(
            universe_id=tuid,
            name=f"{raw_name} (Imported)" if existing_tr else raw_name,
            category=tr_item.get("category", "Physical"),
            description=tr_item.get("description", ""),
            origin=tr_item.get("origin", ""),
            inheritance_conditions=tr_item.get("inheritance_conditions", ""),
            known_exceptions=tr_item.get("known_exceptions", ""),
            linked_lore_id=ll.id if ll else None,
            canon_status=tr_item.get("canon_status", "Confirmed Canon"),
            notes=tr_item.get("notes", ""),
            created_at=now, updated_at=now,
        )
        db.add(ntr)
        db.flush()
        if exp_id is not None:
            trait_export_map[exp_id] = ntr
        traits_imp += 1

    bl_export_map: dict[Any, Bloodline] = {}
    for bl_item in request.payload.get("bloodlines", []) or []:
        if not isinstance(bl_item, dict) or not str(bl_item.get("name", "")).strip():
            continue
        exp_id = bl_item.get("export_id", bl_item.get("id"))
        tu = uni_export_map.get(bl_item.get("universe_export_id"))
        tuid = tu.id if tu else None
        raw_name = bl_item["name"].strip()
        existing_bl = db.scalar(select(Bloodline).where(Bloodline.universe_id == tuid, Bloodline.name.ilike(raw_name)))
        if existing_bl and request.duplicate_strategy == "skip":
            if exp_id is not None:
                bl_export_map[exp_id] = existing_bl
            continue
        fa = char_export_map.get(bl_item.get("founding_ancestor_export_id"))
        pl = loc_export_map.get(bl_item.get("primary_location_export_id"))
        cv = civ_export_map.get(bl_item.get("civilization_export_id"))
        sp = sp_export_map.get(bl_item.get("species_export_id"))
        nbl = Bloodline(
            universe_id=tuid,
            name=f"{raw_name} (Imported)" if existing_bl else raw_name,
            alt_names=bl_item.get("alt_names", ""),
            description=bl_item.get("description", ""),
            origin=bl_item.get("origin", ""),
            founding_ancestor_id=fa.id if fa else None,
            primary_location_id=pl.id if pl else None,
            civilization_id=cv.id if cv else None,
            species_id=sp.id if sp else None,
            historical_background=bl_item.get("historical_background", ""),
            special_characteristics=bl_item.get("special_characteristics", ""),
            political_significance=bl_item.get("political_significance", ""),
            status=bl_item.get("status", "Active"),
            canon_status=bl_item.get("canon_status", "Confirmed Canon"),
            tags=bl_item.get("tags", ""), notes=bl_item.get("notes", ""),
            created_at=now, updated_at=now,
        )
        db.add(nbl)
        db.flush()
        if exp_id is not None:
            bl_export_map[exp_id] = nbl

        branch_map: dict[Any, BloodlineBranch] = {}
        for br_item in bl_item.get("branches", []) or []:
            if not isinstance(br_item, dict) or not str(br_item.get("name", "")).strip():
                continue
            bfc = char_export_map.get(br_item.get("founding_character_export_id"))
            bpl = loc_export_map.get(br_item.get("primary_location_export_id"))
            nbr = BloodlineBranch(
                bloodline_id=nbl.id,
                founding_character_id=bfc.id if bfc else None,
                primary_location_id=bpl.id if bpl else None,
                name=br_item["name"].strip(),
                origin=br_item.get("origin", ""), description=br_item.get("description", ""),
                historical_background=br_item.get("historical_background", ""),
                distinguishing_traits=br_item.get("distinguishing_traits", ""),
                status=br_item.get("status", "Active"), notes=br_item.get("notes", ""),
                created_at=now, updated_at=now,
            )
            db.add(nbr)
            db.flush()
            b_exp = br_item.get("export_id")
            if b_exp is not None:
                branch_map[b_exp] = nbr
        for br_item in bl_item.get("branches", []) or []:
            b_exp = br_item.get("export_id")
            bp_exp = br_item.get("parent_branch_export_id")
            if b_exp in branch_map and bp_exp in branch_map and branch_map[b_exp].id != branch_map[bp_exp].id:
                branch_map[b_exp].parent_branch_id = branch_map[bp_exp].id

        for m in bl_item.get("memberships", []) or []:
            ch_o = char_export_map.get(m.get("character_export_id"))
            br_o = branch_map.get(m.get("branch_export_id"))
            if ch_o and not db.scalar(select(BloodlineMembership).where(
                BloodlineMembership.bloodline_id == nbl.id,
                BloodlineMembership.character_id == ch_o.id,
                BloodlineMembership.branch_id == (br_o.id if br_o else None),
            )):
                db.add(BloodlineMembership(
                    bloodline_id=nbl.id, branch_id=br_o.id if br_o else None, character_id=ch_o.id,
                    lineage_type=m.get("lineage_type", "Biological"),
                    generation_label=m.get("generation_label", ""),
                    is_confirmed=bool(m.get("is_confirmed", True)),
                    notes=m.get("notes", ""), created_at=now,
                ))
        for bt in bl_item.get("traits", []) or []:
            tr_o = trait_export_map.get(bt.get("trait_export_id"))
            br_o = branch_map.get(bt.get("branch_export_id"))
            if tr_o and not db.scalar(select(BloodlineTrait).where(
                BloodlineTrait.bloodline_id == nbl.id,
                BloodlineTrait.branch_id == (br_o.id if br_o else None),
                BloodlineTrait.trait_id == tr_o.id,
            )):
                db.add(BloodlineTrait(
                    bloodline_id=nbl.id, branch_id=br_o.id if br_o else None,
                    trait_id=tr_o.id, notes=bt.get("notes", ""), created_at=now,
                ))
        for ev in bl_item.get("events", []) or []:
            if isinstance(ev, dict) and str(ev.get("name", "")).strip():
                br_o = branch_map.get(ev.get("branch_export_id"))
                el = loc_export_map.get(ev.get("location_export_id"))
                mapped_cids = [
                    char_export_map[cid].id
                    for cid in (ev.get("relevant_character_export_ids") or [])
                    if cid in char_export_map
                ]
                db.add(BloodlineHistoricalEvent(
                    bloodline_id=nbl.id, branch_id=br_o.id if br_o else None,
                    event_type=ev.get("event_type", "Other"), name=ev["name"].strip(),
                    description=ev.get("description", ""), location_id=el.id if el else None,
                    timeline_reference=ev.get("timeline_reference", ""),
                    status_before=ev.get("status_before", ""), status_after=ev.get("status_after", ""),
                    relevant_character_ids_json=json.dumps(mapped_cids),
                    lore_refs_json=json.dumps(ev.get("lore_refs", []), ensure_ascii=False),
                    notes=ev.get("notes", ""), created_at=now,
                ))
        bls_imp += 1

    for ex_item in request.payload.get("character_trait_expressions", []) or []:
        ch_o = char_export_map.get(ex_item.get("character_export_id"))
        tr_o = trait_export_map.get(ex_item.get("trait_export_id"))
        bl_o = bl_export_map.get(ex_item.get("bloodline_export_id"))
        if ch_o and tr_o and not db.scalar(select(CharacterTraitExpression).where(
            CharacterTraitExpression.character_id == ch_o.id,
            CharacterTraitExpression.trait_id == tr_o.id,
        )):
            db.add(CharacterTraitExpression(
                character_id=ch_o.id, trait_id=tr_o.id,
                bloodline_id=bl_o.id if bl_o else None,
                expression_status=ex_item.get("expression_status", "Expressed"),
                notes=ex_item.get("notes", ""), created_at=now, updated_at=now,
            ))

    # 9. Timeline & Temporal Canon (V0.7)
    ts_imp = tl_imp = ev_imp = 0
    ts_export_map: dict[Any, TimeSystem] = {}
    for item in request.payload.get("time_systems", []) or []:
        if not isinstance(item, dict) or not str(item.get("name", "")).strip():
            continue
        exp_id = item.get("export_id", item.get("id"))
        tu = uni_export_map.get(item.get("universe_export_id"))
        tuid = tu.id if tu else None
        raw_name = item["name"].strip()
        ex_ts = db.scalar(select(TimeSystem).where(TimeSystem.universe_id == tuid, TimeSystem.name.ilike(raw_name)))
        if ex_ts and request.duplicate_strategy == "skip":
            if exp_id is not None:
                ts_export_map[exp_id] = ex_ts
            continue
        nts = TimeSystem(
            universe_id=tuid, scope_entity_type=item.get("scope_entity_type", "Universe"),
            scope_entity_id=item.get("scope_entity_id"),
            name=f"{raw_name} (Imported)" if ex_ts else raw_name,
            description=item.get("description", ""), calendar_name=item.get("calendar_name", ""),
            calendar_type=item.get("calendar_type", "Standard"), is_complete=bool(item.get("is_complete", False)),
            year_length_note=item.get("year_length_note", ""), day_length_note=item.get("day_length_note", ""),
            months_json=json.dumps(item.get("months", []), ensure_ascii=False),
            epoch_reference=item.get("epoch_reference", ""), date_format_pattern=item.get("date_format_pattern", ""),
            canon_status=item.get("canon_status", "Confirmed Canon"), notes=item.get("notes", ""),
            created_at=now, updated_at=now,
        )
        db.add(nts)
        db.flush()
        if exp_id is not None:
            ts_export_map[exp_id] = nts
        for u in item.get("units", []) or []:
            if isinstance(u, dict) and str(u.get("name", "")).strip():
                db.add(TimeUnit(
                    time_system_id=nts.id, name=u["name"].strip(),
                    plural_name=u.get("plural_name", ""), symbol=u.get("symbol", ""),
                    order_index=u.get("order_index", 1), units_per_parent=u.get("units_per_parent"),
                    parent_unit_name=u.get("parent_unit_name", ""), notes=u.get("notes", ""),
                    created_at=now,
                ))
        ts_imp += 1

    for c_item in request.payload.get("time_conversions", []) or []:
        so = ts_export_map.get(c_item.get("source_export_id"))
        to = ts_export_map.get(c_item.get("target_export_id"))
        if so and to:
            lo = loc_export_map.get(c_item.get("location_export_id"))
            db.add(TimeConversion(
                source_time_system_id=so.id, target_time_system_id=to.id,
                source_quantity=float(c_item.get("source_quantity", 1)), source_unit=c_item.get("source_unit", "hour"),
                target_quantity=float(c_item.get("target_quantity", 1)), target_unit=c_item.get("target_unit", "hour"),
                direction_mode=c_item.get("direction_mode", "bidirectional"),
                conversion_type=c_item.get("conversion_type", "constant"),
                temporal_condition=c_item.get("temporal_condition", "Normal"),
                location_id=lo.id if lo else None, validity_period=c_item.get("validity_period", ""),
                condition_rules=c_item.get("condition_rules", ""), exceptions=c_item.get("exceptions", ""),
                is_ambiguous=bool(c_item.get("is_ambiguous", False)),
                canon_status=c_item.get("canon_status", "Confirmed Canon"), notes=c_item.get("notes", ""),
                created_at=now, updated_at=now,
            ))

    tl_export_map: dict[Any, Timeline] = {}
    for item in request.payload.get("timelines", []) or []:
        if not isinstance(item, dict) or not str(item.get("name", "")).strip():
            continue
        exp_id = item.get("export_id", item.get("id"))
        tu = uni_export_map.get(item.get("universe_export_id"))
        tuid = tu.id if tu else None
        raw_name = item["name"].strip()
        ex_tl = db.scalar(select(Timeline).where(Timeline.universe_id == tuid, Timeline.name.ilike(raw_name)))
        if ex_tl and request.duplicate_strategy == "skip":
            if exp_id is not None:
                tl_export_map[exp_id] = ex_tl
            continue
        pts = ts_export_map.get(item.get("primary_time_system_export_id"))
        ntl = Timeline(
            universe_id=tuid, primary_time_system_id=pts.id if pts else None,
            name=f"{raw_name} (Imported)" if ex_tl else raw_name,
            timeline_type=item.get("timeline_type", "Main"), description=item.get("description", ""),
            status=item.get("status", "Confirmed"), branch_origin_note=item.get("branch_origin_note", ""),
            canon_status=item.get("canon_status", "Confirmed Canon"), tags=item.get("tags", ""),
            notes=item.get("notes", ""), created_at=now, updated_at=now,
        )
        db.add(ntl)
        db.flush()
        if exp_id is not None:
            tl_export_map[exp_id] = ntl
        tl_imp += 1

    ev_export_map: dict[Any, Event] = {}
    for item in request.payload.get("events", []) or []:
        if not isinstance(item, dict) or not str(item.get("name", "")).strip():
            continue
        exp_id = item.get("export_id", item.get("id"))
        tu = uni_export_map.get(item.get("universe_export_id"))
        tuid = tu.id if tu else None
        raw_name = item["name"].strip()
        ex_ev = db.scalar(select(Event).where(Event.universe_id == tuid, Event.name.ilike(raw_name)))
        if ex_ev and request.duplicate_strategy == "skip":
            if exp_id is not None:
                ev_export_map[exp_id] = ex_ev
            continue
        pts = ts_export_map.get(item.get("primary_time_system_export_id"))
        nev = Event(
            universe_id=tuid,
            series_id=series_export_map[item["series_export_id"]].id if item.get("series_export_id") in series_export_map else None,
            project_id=proj_export_map[item["project_export_id"]].id if item.get("project_export_id") in proj_export_map else None,
            part_id=part_export_map[item["part_export_id"]].id if item.get("part_export_id") in part_export_map else None,
            primary_time_system_id=pts.id if pts else None,
            name=f"{raw_name} (Imported)" if ex_ev else raw_name,
            description=item.get("description", ""), category=item.get("category", "Historical"),
            importance=item.get("importance", "Secondary"), status=item.get("status", "Confirmed"),
            canon_status=item.get("canon_status", "Unconfirmed"),
            duration_type=item.get("duration_type", "Instantaneous"),
            duration_note=item.get("duration_note", ""), repetition_rule=item.get("repetition_rule", ""),
            date_precision=item.get("date_precision", "Unknown"),
            primary_date_label=item.get("primary_date_label", ""),
            sort_order_num=item.get("sort_order_num"),
            earliest_date_label=item.get("earliest_date_label", ""),
            latest_date_label=item.get("latest_date_label", ""),
            estimated_date_label=item.get("estimated_date_label", ""),
            confidence_level=item.get("confidence_level", "Unknown"),
            uncertainty_notes=item.get("uncertainty_notes", ""),
            is_temporal_anomaly=bool(item.get("is_temporal_anomaly", False)),
            tags=item.get("tags", ""), notes=item.get("notes", ""),
            created_at=now, updated_at=now,
        )
        db.add(nev)
        db.flush()
        if exp_id is not None:
            ev_export_map[exp_id] = nev
        for t_exp in item.get("timeline_export_ids", []) or []:
            if t_exp in tl_export_map:
                db.add(TimelineEvent(timeline_id=tl_export_map[t_exp].id, event_id=nev.id, created_at=now))
        for t in item.get("timestamps", []) or []:
            if isinstance(t, dict) and str(t.get("date_label", "")).strip():
                db.add(EventTimestamp(
                    event_id=nev.id,
                    time_system_id=ts_export_map[t["time_system_export_id"]].id if t.get("time_system_export_id") in ts_export_map else None,
                    clock_role=t.get("clock_role", "Primary Story-World"),
                    character_id=char_export_map[t["character_export_id"]].id if t.get("character_export_id") in char_export_map else None,
                    location_id=loc_export_map[t["location_export_id"]].id if t.get("location_export_id") in loc_export_map else None,
                    date_label=t["date_label"], end_date_label=t.get("end_date_label", ""),
                    elapsed_label=t.get("elapsed_label", ""), precision=t.get("precision", "Approximate Date"),
                    source_label=t.get("source_label", ""), is_disputed=bool(t.get("is_disputed", False)),
                    is_primary_display=bool(t.get("is_primary_display", False)), notes=t.get("notes", ""),
                    created_at=now,
                ))
        for s in item.get("sources", []) or []:
            if isinstance(s, dict) and str(s.get("source_label", "")).strip():
                db.add(ChronologySource(
                    event_id=nev.id, source_type=s.get("source_type", "Manual"),
                    source_record_id=s.get("source_record_id"), source_label=s["source_label"],
                    proposed_date_label=s.get("proposed_date_label", ""),
                    reliability_note=s.get("reliability_note", ""),
                    canon_status=s.get("canon_status", "Unconfirmed"),
                    excerpt_notes=s.get("excerpt_notes", ""), created_at=now,
                ))
        ev_imp += 1

    for r in request.payload.get("event_relationships", []) or []:
        se = ev_export_map.get(r.get("source_export_id"))
        te = ev_export_map.get(r.get("target_export_id"))
        rt = r.get("relation_type", "Before")
        if se and te and se.id != te.id and not db.scalar(select(EventRelationship).where(
            EventRelationship.source_event_id == se.id, EventRelationship.target_event_id == te.id, EventRelationship.relation_type == rt
        )):
            db.add(EventRelationship(source_event_id=se.id, target_event_id=te.id, relation_type=rt, canon_status=r.get("canon_status", "Confirmed Canon"), notes=r.get("notes", ""), created_at=now))

    for k in request.payload.get("character_knowledge_records", []) or []:
        co = char_export_map.get(k.get("character_export_id"))
        if co and str(k.get("information_title", "")).strip():
            db.add(CharacterKnowledgeRecord(
                character_id=co.id,
                event_id=ev_export_map[k["event_export_id"]].id if k.get("event_export_id") in ev_export_map else None,
                information_title=k["information_title"], learned_date_label=k.get("learned_date_label", ""),
                time_system_id=ts_export_map[k["time_system_export_id"]].id if k.get("time_system_export_id") in ts_export_map else None,
                how_learned=k.get("how_learned", "Unknown"),
                informed_by_character_id=char_export_map[k["informed_by_character_export_id"]].id if k.get("informed_by_character_export_id") in char_export_map else None,
                informed_by_label=k.get("informed_by_label", ""), is_accurate=k.get("is_accurate", "Unknown"),
                completeness=k.get("completeness", "Unknown"), character_belief=k.get("character_belief", ""),
                was_later_corrected=bool(k.get("was_later_corrected", False)),
                correction_note=k.get("correction_note", ""), evidence_source=k.get("evidence_source", ""),
                notes=k.get("notes", ""), created_at=now, updated_at=now,
            ))

    # 10. Story & Chapter Manager (V0.8)
    ch_imp = 0
    for tmpl in request.payload.get("treatment_templates", []) or []:
        if isinstance(tmpl, dict) and str(tmpl.get("name", "")).strip():
            nm = tmpl["name"].strip()
            if db.scalar(select(TreatmentTemplate).where(TreatmentTemplate.name.ilike(nm))) is None:
                db.add(TreatmentTemplate(
                    name=nm, description=tmpl.get("description", ""),
                    sections_json=json.dumps(tmpl.get("sections", []), ensure_ascii=False), created_at=now,
                ))
    for item in request.payload.get("chapters", []) or []:
        if not isinstance(item, dict) or not str(item.get("title", "")).strip():
            continue
        proj_obj = proj_export_map.get(item.get("project_export_id"))
        if not proj_obj:
            continue
        raw_title = item["title"].strip()
        ex_ch = db.scalar(select(Chapter).where(Chapter.project_id == proj_obj.id, Chapter.title.ilike(raw_title)))
        if ex_ch and request.duplicate_strategy == "skip":
            continue
        nch = Chapter(
            project_id=proj_obj.id,
            part_id=part_export_map[item["part_export_id"]].id if item.get("part_export_id") in part_export_map else None,
            chapter_code=item.get("chapter_code", ""),
            title=f"{raw_title} (Imported)" if ex_ch else raw_title,
            chapter_number=item.get("chapter_number", 1),
            reading_order_num=item.get("reading_order_num"),
            description=item.get("description", ""), summary=item.get("summary", ""),
            status=item.get("status", "Planned"), importance=item.get("importance", "Standard"),
            canon_status=item.get("canon_status", "Unconfirmed"), tags=item.get("tags", ""),
            word_count=item.get("word_count", 0), char_count=item.get("char_count", 0),
            pov_mode=item.get("pov_mode", "Third Person Limited"),
            narrative_perspective=item.get("narrative_perspective", ""), tense=item.get("tense", "Past"),
            narrator_label=item.get("narrator_label", ""), tone=item.get("tone", ""),
            primary_character_id=char_export_map[item["primary_character_export_id"]].id if item.get("primary_character_export_id") in char_export_map else None,
            timeline_id=tl_export_map[item["timeline_export_id"]].id if item.get("timeline_export_id") in tl_export_map else None,
            chronology_label=item.get("chronology_label", ""), narrative_type=item.get("narrative_type", "Standard"),
            is_nonlinear=bool(item.get("is_nonlinear", False)), version_seq=1, created_at=now, updated_at=now,
        )
        db.add(nch)
        db.flush()
        c_obj = item.get("content") or {}
        db.add(ChapterContent(
            chapter_id=nch.id, synopsis=c_obj.get("synopsis", ""), prose_html=c_obj.get("prose_html", ""),
            prose_text=c_obj.get("prose_text", ""), author_notes=c_obj.get("author_notes", ""),
            continuity_notes=c_obj.get("continuity_notes", ""), revision_notes=c_obj.get("revision_notes", ""),
            updated_at=now,
        ))
        tr_obj = item.get("treatment") or {}
        db.add(ChapterTreatment(
            chapter_id=nch.id, template_name=tr_obj.get("template_name", "Standard Treatment"),
            one_paragraph_outline=tr_obj.get("one_paragraph_outline", ""),
            detailed_treatment=tr_obj.get("detailed_treatment", ""),
            scene_by_scene_treatment=tr_obj.get("scene_by_scene_treatment", ""),
            character_focus_treatment=tr_obj.get("character_focus_treatment", ""),
            plot_focus_treatment=tr_obj.get("plot_focus_treatment", ""),
            conflict_resolution=tr_obj.get("conflict_resolution", ""),
            objectives=tr_obj.get("objectives", ""), setup_payoff=tr_obj.get("setup_payoff", ""),
            foreshadowing=tr_obj.get("foreshadowing", ""), revelations=tr_obj.get("revelations", ""),
            emotional_progression=tr_obj.get("emotional_progression", ""),
            consequences=tr_obj.get("consequences", ""), updated_at=now,
        ))
        for s_item in item.get("scenes", []) or []:
            if isinstance(s_item, dict) and str(s_item.get("title", "")).strip():
                db.add(Scene(
                    chapter_id=nch.id, scene_number=s_item.get("scene_number", 1),
                    title=s_item["title"], summary=s_item.get("summary", ""),
                    purpose=s_item.get("purpose", ""),
                    location_id=loc_export_map[s_item["location_export_id"]].id if s_item.get("location_export_id") in loc_export_map else None,
                    event_id=ev_export_map[s_item["event_export_id"]].id if s_item.get("event_export_id") in ev_export_map else None,
                    time_system_id=ts_export_map[s_item["time_system_export_id"]].id if s_item.get("time_system_export_id") in ts_export_map else None,
                    time_label=s_item.get("time_label", ""), chronology_type=s_item.get("chronology_type", "Standard"),
                    pov_character_id=char_export_map[s_item["pov_character_export_id"]].id if s_item.get("pov_character_export_id") in char_export_map else None,
                    narrative_perspective=s_item.get("narrative_perspective", ""), tense=s_item.get("tense", ""),
                    narrator_label=s_item.get("narrator_label", ""), tone=s_item.get("tone", ""),
                    status=s_item.get("status", "Planned"), draft_html=s_item.get("draft_html", ""),
                    draft_text=s_item.get("draft_text", ""), word_count=s_item.get("word_count", 0),
                    notes=s_item.get("notes", ""), version_seq=1, created_at=now, updated_at=now,
                ))
        for rv in item.get("revisions", []) or []:
            if isinstance(rv, dict):
                db.add(StoryRevision(
                    scope_type="chapter", scope_id=nch.id,
                    revision_number=rv.get("revision_number", 1),
                    revision_label=rv.get("revision_label", "Revision"),
                    is_alternate_draft=bool(rv.get("is_alternate_draft", False)),
                    content_html=rv.get("content_html", ""), content_text=rv.get("content_text", ""),
                    word_count=rv.get("word_count", 0), revision_notes=rv.get("revision_notes", ""),
                    created_at=now,
                ))
        ch_imp += 1

    # 11. Plot Threads (V0.9)
    for pt_item in request.payload.get("plot_threads", []) or []:
        if isinstance(pt_item, dict) and str(pt_item.get("name", "")).strip():
            tu = uni_export_map.get(pt_item.get("universe_export_id"))
            tuid = tu.id if tu else None
            if not db.scalar(select(PlotThread).where(PlotThread.universe_id == tuid, PlotThread.name.ilike(pt_item["name"].strip()))):
                db.add(PlotThread(
                    universe_id=tuid, name=pt_item["name"].strip(), description=pt_item.get("description", ""),
                    category=pt_item.get("category", "Mystery"), importance=pt_item.get("importance", "Secondary"),
                    status=pt_item.get("status", "Planned"), first_introduction=pt_item.get("first_introduction", ""),
                    expected_payoff=pt_item.get("expected_payoff", ""), actual_resolution=pt_item.get("actual_resolution", ""),
                    notes=pt_item.get("notes", ""), created_at=now, updated_at=now,
                ))

    if request.import_theme and imported_theme:
        settings = get_or_create_settings(db)
        settings.theme = imported_theme
        settings.updated_at = now

    db.commit()

    message = (
        f"Imported {u_imp} universe(s), {s_imp} series, {p_imp} project(s), {pt_imp} part(s), "
        f"{c_imp} character(s), {locs_imp} location(s), {civs_imp} civilization(s), {sp_imp} species, "
        f"{lore_imp} lore entry(ies), {rels_imp} relationship(s), {bls_imp} bloodline(s), {traits_imp} trait(s), "
        f"{ts_imp} time system(s), {tl_imp} timeline(s), {ev_imp} event(s), and {ch_imp} chapter(s)."
    )
    return ImportSummary(
        schema_version_detected=schema_version,
        universes_imported=u_imp, universes_skipped=u_skip, universes_renamed=u_ren,
        series_imported=s_imp, series_skipped=s_skip, series_renamed=s_ren,
        projects_imported=p_imp, projects_skipped=p_skip, projects_renamed=p_ren,
        parts_imported=pt_imp, parts_skipped=pt_skip, parts_renamed=pt_ren,
        characters_imported=c_imp, characters_skipped=c_skip, characters_renamed=c_ren,
        locations_imported=locs_imp, civilizations_imported=civs_imp, species_imported=sp_imp,
        lore_imported=lore_imp,
        relationships_imported=rels_imp, bloodlines_imported=bls_imp, traits_imported=traits_imp,
        time_systems_imported=ts_imp, timelines_imported=tl_imp, events_imported=ev_imp,
        chapters_imported=ch_imp,
        warnings=warnings,
        message=message,
    )
