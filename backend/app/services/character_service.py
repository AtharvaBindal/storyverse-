"""Service layer for Storyverse V0.3 Character Studio."""

from __future__ import annotations

import json
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, joinedload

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
from app.models.part import Part
from app.models.project import Project
from app.models.series import Series
from app.models.universe import Universe
from app.schemas.character import (
    AbilityCreate,
    AbilityRead,
    AbilityUpdate,
    AliasCreate,
    AliasRead,
    AppearanceSchema,
    AssociationCreate,
    AssociationRead,
    BackgroundSchema,
    CharacterCreate,
    CharacterFullRead,
    CharacterListResponse,
    CharacterSummaryRead,
    CharacterUpdate,
    CustomNoteItem,
    DevelopmentCreate,
    DevelopmentRead,
    DevelopmentUpdate,
    DialogueProfileSchema,
    DialogueSampleCreate,
    DialogueSampleRead,
    DialogueSampleUpdate,
    GoalSchema,
    PersonalitySchema,
    PsychologySchema,
    SkillCreate,
    SkillRead,
    SkillUpdate,
)
from app.utils.file_utils import delete_cover_image_file, validate_and_save_cover_image
from app.utils.time_utils import utc_now

PERSONALITY_LIST_FIELDS = (
    "primary_traits",
    "secondary_traits",
    "strengths",
    "weaknesses",
    "fears",
    "desires",
    "motivations",
    "ambitions",
    "beliefs",
    "values",
    "emotional_tendencies",
    "habits",
    "quirks",
    "likes",
    "dislikes",
    "insecurities",
    "internal_conflicts",
    "external_conflicts",
)

DIALOGUE_LIST_FIELDS = (
    "common_expressions",
    "speech_habits",
    "frequent_phrases",
    "avoided_phrases",
)


def _loads_list(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(x).strip() for x in parsed if str(x).strip()]
    except (ValueError, TypeError):
        pass
    return []


def _dumps_list(items: list[str] | None) -> str:
    cleaned = [str(x).strip() for x in (items or []) if str(x).strip()]
    return json.dumps(cleaned, ensure_ascii=False)


def _loads_custom_notes(raw: str | None) -> list[CustomNoteItem]:
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            out = []
            for item in parsed:
                if isinstance(item, dict) and str(item.get("label", "")).strip():
                    out.append(CustomNoteItem(label=str(item["label"]).strip(), value=str(item.get("value", ""))))
            return out
    except (ValueError, TypeError):
        pass
    return []


def _to_appearance(row: CharacterAppearance | None) -> AppearanceSchema:
    if row is None:
        return AppearanceSchema()
    return AppearanceSchema(
        height=row.height,
        weight=row.weight,
        body_type=row.body_type,
        skin_tone=row.skin_tone,
        hair_colour=row.hair_colour,
        hair_style=row.hair_style,
        eye_colour=row.eye_colour,
        facial_features=row.facial_features,
        distinguishing_marks=row.distinguishing_marks,
        scars=row.scars,
        tattoos=row.tattoos,
        clothing_style=row.clothing_style,
        accessories=row.accessories,
        general_description=row.general_description,
        custom_notes=_loads_custom_notes(row.custom_notes_json),
    )


def _to_personality(row: CharacterPersonality | None) -> PersonalitySchema:
    if row is None:
        return PersonalitySchema()
    data: dict[str, Any] = {f: _loads_list(getattr(row, f"{f}_json")) for f in PERSONALITY_LIST_FIELDS}
    data["moral_alignment"] = row.moral_alignment
    data["temperament"] = row.temperament
    data["detailed_description"] = row.detailed_description
    return PersonalitySchema(**data)


def _to_psychology(row: CharacterPsychology | None) -> PsychologySchema:
    if row is None:
        return PsychologySchema()
    return PsychologySchema(
        decision_making_style=row.decision_making_style,
        reaction_under_pressure=row.reaction_under_pressure,
        response_to_danger=row.response_to_danger,
        response_to_betrayal=row.response_to_betrayal,
        response_to_authority=row.response_to_authority,
        attitude_towards_power=row.attitude_towards_power,
        attitude_towards_death=row.attitude_towards_death,
        attitude_towards_relationships=row.attitude_towards_relationships,
        social_behaviour=row.social_behaviour,
        conflict_resolution_style=row.conflict_resolution_style,
        emotional_expression=row.emotional_expression,
        psychological_vulnerabilities=row.psychological_vulnerabilities,
        notes=row.notes,
    )


def _to_background(row: CharacterBackground | None) -> BackgroundSchema:
    if row is None:
        return BackgroundSchema()
    return BackgroundSchema(
        childhood=row.childhood,
        family_background=row.family_background,
        education_training=row.education_training,
        childhood_events=row.childhood_events,
        past_experiences=row.past_experiences,
        major_achievements=row.major_achievements,
        major_failures=row.major_failures,
        traumatic_experiences=row.traumatic_experiences,
        previous_affiliations=row.previous_affiliations,
        previous_occupations=row.previous_occupations,
        significant_historical_events=row.significant_historical_events,
        personal_history_summary=row.personal_history_summary,
        biography=row.biography,
    )


def _to_dialogue_profile(row: CharacterDialogueProfile | None) -> DialogueProfileSchema:
    if row is None:
        return DialogueProfileSchema()
    data: dict[str, Any] = {f: _loads_list(getattr(row, f"{f}_json")) for f in DIALOGUE_LIST_FIELDS}
    data.update(
        {
            "speaking_style": row.speaking_style,
            "vocabulary_complexity": row.vocabulary_complexity,
            "sentence_length": row.sentence_length,
            "tone": row.tone,
            "accent_dialect": row.accent_dialect,
            "humour_style": row.humour_style,
            "argument_behaviour": row.argument_behaviour,
            "emotional_conversation_behaviour": row.emotional_conversation_behaviour,
            "lying_behaviour": row.lying_behaviour,
            "authority_speech_behaviour": row.authority_speech_behaviour,
            "friend_speech_behaviour": row.friend_speech_behaviour,
        }
    )
    return DialogueProfileSchema(**data)


def _to_goals(row: CharacterGoal | None) -> GoalSchema:
    if row is None:
        return GoalSchema()
    return GoalSchema(
        primary_goal=row.primary_goal,
        secondary_goals=_loads_list(row.secondary_goals_json),
        long_term_ambitions=row.long_term_ambitions,
        short_term_objectives=row.short_term_objectives,
        personal_mission=row.personal_mission,
        wants=row.wants,
        needs=row.needs,
        obstacles=row.obstacles,
        willing_to_sacrifice=row.willing_to_sacrifice,
    )


def _to_dev_read(row: CharacterDevelopment) -> DevelopmentRead:
    return DevelopmentRead(
        id=row.id,
        entry_type=row.entry_type,
        title=row.title,
        description=row.description,
        state_layer=row.state_layer,
        universe_id=row.universe_id,
        universe_name=row.universe.name if row.universe else None,
        series_id=row.series_id,
        series_name=row.series.name if row.series else None,
        project_id=row.project_id,
        project_title=row.project.title if row.project else None,
        part_id=row.part_id,
        part_title=row.part.title if row.part else None,
        timeline_reference=row.timeline_reference,
        canon_status=row.canon_status,
        created_at=row.created_at,
        updated_at=row.updated_at,
    )


def _to_assoc_read(row: CharacterProjectAssociation) -> AssociationRead:
    return AssociationRead(
        id=row.id,
        series_id=row.series_id,
        series_name=row.series.name if row.series else None,
        project_id=row.project_id,
        project_title=row.project.title if row.project else None,
        project_type=row.project.project_type if row.project else None,
        role_note=row.role_note,
        appearance_note=row.appearance_note,
        created_at=row.created_at,
    )


def _batch_character_counts(db: Session, char_ids: list[int]) -> dict[int, dict[str, Any]]:
    result: dict[int, dict[str, Any]] = {
        cid: {"aliases": [], "abilities": 0, "skills": 0, "devs": 0, "assocs": 0}
        for cid in char_ids
    }
    if not char_ids:
        return result

    for cid, val in db.execute(
        select(CharacterAlias.character_id, CharacterAlias.value)
        .where(CharacterAlias.character_id.in_(char_ids))
        .order_by(CharacterAlias.id.asc())
    ).all():
        result[int(cid)]["aliases"].append(val)

    for model, key in (
        (CharacterAbility, "abilities"),
        (CharacterSkill, "skills"),
        (CharacterDevelopment, "devs"),
        (CharacterProjectAssociation, "assocs"),
    ):
        for cid, cnt in db.execute(
            select(model.character_id, func.count(model.id))
            .where(model.character_id.in_(char_ids))
            .group_by(model.character_id)
        ).all():
            result[int(cid)][key] = int(cnt)

    return result


def list_characters(
    db: Session,
    search: str | None = None,
    universe_id: int | None = None,
    category: str | None = None,
    status: str | None = None,
    species: str | None = None,
    importance: str | None = None,
    series_id: int | None = None,
    project_id: int | None = None,
    sort: str = "updated_desc",
    limit: int = 50,
    offset: int = 0,
) -> CharacterListResponse:
    stmt = select(Character).options(joinedload(Character.universe))

    if universe_id is not None:
        stmt = stmt.where(Character.universe_id == universe_id)
    if category and category.strip():
        stmt = stmt.where(func.lower(Character.category) == category.strip().lower())
    if status and status.strip():
        stmt = stmt.where(func.lower(Character.status) == status.strip().lower())
    if species and species.strip():
        stmt = stmt.where(Character.species.ilike(f"%{species.strip()}%"))
    if importance and importance.strip():
        stmt = stmt.where(func.lower(Character.importance) == importance.strip().lower())

    if series_id is not None or project_id is not None:
        assoc_sub = select(CharacterProjectAssociation.character_id)
        if series_id is not None:
            assoc_sub = assoc_sub.outerjoin(
                Project, CharacterProjectAssociation.project_id == Project.id
            ).where(
                or_(
                    CharacterProjectAssociation.series_id == series_id,
                    Project.series_id == series_id,
                )
            )
        if project_id is not None:
            assoc_sub = assoc_sub.where(CharacterProjectAssociation.project_id == project_id)
        stmt = stmt.where(Character.id.in_(assoc_sub))

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        alias_ids = select(CharacterAlias.character_id).where(CharacterAlias.value.ilike(pattern))
        ability_ids = select(CharacterAbility.character_id).where(
            or_(CharacterAbility.name.ilike(pattern), CharacterAbility.description.ilike(pattern))
        )
        trait_ids = select(CharacterPersonality.character_id).where(
            or_(
                CharacterPersonality.primary_traits_json.ilike(pattern),
                CharacterPersonality.secondary_traits_json.ilike(pattern),
                CharacterPersonality.strengths_json.ilike(pattern),
                CharacterPersonality.weaknesses_json.ilike(pattern),
                CharacterPersonality.detailed_description.ilike(pattern),
            )
        )
        uni_ids = select(Universe.id).where(Universe.name.ilike(pattern))
        stmt = stmt.where(
            or_(
                Character.full_name.ilike(pattern),
                Character.first_name.ilike(pattern),
                Character.last_name.ilike(pattern),
                Character.species.ilike(pattern),
                Character.short_description.ilike(pattern),
                Character.universe_id.in_(uni_ids),
                Character.id.in_(alias_ids),
                Character.id.in_(ability_ids),
                Character.id.in_(trait_ids),
            )
        )

    total = int(db.scalar(select(func.count()).select_from(stmt.subquery())) or 0)

    sort_map = {
        "updated_desc": Character.updated_at.desc(),
        "updated_asc": Character.updated_at.asc(),
        "created_desc": Character.created_at.desc(),
        "name_asc": func.lower(Character.full_name).asc(),
        "name_desc": func.lower(Character.full_name).desc(),
    }
    stmt = stmt.order_by(sort_map.get(sort, Character.updated_at.desc()), Character.id.desc())
    rows = list(db.scalars(stmt.offset(offset).limit(limit)).all())
    meta_map = _batch_character_counts(db, [r.id for r in rows])

    items = [
        CharacterSummaryRead(
            id=r.id,
            universe_id=r.universe_id,
            universe_name=r.universe.name if r.universe else None,
            full_name=r.full_name,
            species=r.species,
            category=r.category,
            status=r.status,
            importance=r.importance,
            canon_status=r.canon_status,
            profile_image_path=r.profile_image_path,
            short_description=r.short_description,
            is_mystery=r.is_mystery,
            aliases=meta_map[r.id]["aliases"],
            ability_count=meta_map[r.id]["abilities"],
            skill_count=meta_map[r.id]["skills"],
            development_count=meta_map[r.id]["devs"],
            association_count=meta_map[r.id]["assocs"],
            last_accessed_at=r.last_accessed_at,
            created_at=r.created_at,
            updated_at=r.updated_at,
        )
        for r in rows
    ]
    return CharacterListResponse(total=total, items=items)


def get_character_full(
    db: Session, character_id: int, touch_accessed: bool = False
) -> CharacterFullRead | None:
    char = db.scalar(
        select(Character)
        .options(
            joinedload(Character.universe),
            joinedload(Character.aliases),
            joinedload(Character.appearance),
            joinedload(Character.personality),
            joinedload(Character.psychology),
            joinedload(Character.background),
            joinedload(Character.abilities),
            joinedload(Character.skills),
            joinedload(Character.dialogue_profile),
            joinedload(Character.dialogue_samples),
            joinedload(Character.goals),
            joinedload(Character.developments).joinedload(CharacterDevelopment.universe),
            joinedload(Character.developments).joinedload(CharacterDevelopment.series),
            joinedload(Character.developments).joinedload(CharacterDevelopment.project),
            joinedload(Character.developments).joinedload(CharacterDevelopment.part),
            joinedload(Character.associations).joinedload(CharacterProjectAssociation.series),
            joinedload(Character.associations).joinedload(CharacterProjectAssociation.project),
        )
        .where(Character.id == character_id)
    )
    if char is None:
        return None
    if touch_accessed:
        char.last_accessed_at = utc_now()
        db.commit()

    return CharacterFullRead(
        id=char.id,
        universe_id=char.universe_id,
        universe_name=char.universe.name if char.universe else None,
        full_name=char.full_name,
        first_name=char.first_name,
        last_name=char.last_name,
        species=char.species,
        gender=char.gender,
        age=char.age,
        date_of_birth=char.date_of_birth,
        place_of_birth=char.place_of_birth,
        original_location=char.original_location,
        current_location=char.current_location,
        category=char.category,
        original_status=char.original_status,
        status=char.status,
        importance=char.importance,
        canon_status=char.canon_status,
        profile_image_path=char.profile_image_path,
        short_description=char.short_description,
        is_mystery=char.is_mystery,
        last_accessed_at=char.last_accessed_at,
        created_at=char.created_at,
        updated_at=char.updated_at,
        aliases=[AliasRead.model_validate(a) for a in sorted(char.aliases, key=lambda x: x.id)],
        appearance=_to_appearance(char.appearance),
        personality=_to_personality(char.personality),
        psychology=_to_psychology(char.psychology),
        background=_to_background(char.background),
        abilities=[AbilityRead.model_validate(a) for a in sorted(char.abilities, key=lambda x: x.id)],
        skills=[SkillRead.model_validate(s) for s in sorted(char.skills, key=lambda x: x.id)],
        dialogue_profile=_to_dialogue_profile(char.dialogue_profile),
        dialogue_samples=[
            DialogueSampleRead.model_validate(ds) for ds in sorted(char.dialogue_samples, key=lambda x: x.id)
        ],
        goals=_to_goals(char.goals),
        developments=[
            _to_dev_read(d) for d in sorted(char.developments, key=lambda x: x.created_at, reverse=True)
        ],
        associations=[_to_assoc_read(a) for a in sorted(char.associations, key=lambda x: x.id)],
        meta={
            "future_relationships_ready": True,
            "future_timeline_ready": True,
            "schema_version": 3,
        },
    )


def create_character(db: Session, data: CharacterCreate) -> CharacterFullRead:
    if data.universe_id is not None and db.get(Universe, data.universe_id) is None:
        raise LookupError("Selected universe does not exist.")

    now = utc_now()
    char = Character(
        universe_id=data.universe_id,
        full_name=data.full_name,
        first_name=data.first_name.strip(),
        last_name=data.last_name.strip(),
        species=data.species.strip(),
        gender=data.gender.strip(),
        age=data.age.strip(),
        date_of_birth=data.date_of_birth.strip(),
        place_of_birth=data.place_of_birth.strip(),
        original_location=(data.original_location or data.current_location).strip(),
        current_location=data.current_location.strip(),
        category=(data.category or "Supporting").strip(),
        original_status=(data.original_status or data.status or "Alive").strip(),
        status=(data.status or "Alive").strip(),
        importance=(data.importance or "Secondary").strip(),
        canon_status=(data.canon_status or "Confirmed").strip(),
        short_description=data.short_description.strip(),
        is_mystery=data.is_mystery,
        created_at=now,
        updated_at=now,
    )
    db.add(char)
    db.commit()
    return get_character_full(db, char.id)  # type: ignore[return-value]


def update_character(db: Session, character_id: int, data: CharacterUpdate) -> CharacterFullRead | None:
    char = db.get(Character, character_id)
    if char is None:
        return None

    if data.unassign_universe:
        char.universe_id = None
    elif data.universe_id is not None:
        if db.get(Universe, data.universe_id) is None:
            raise LookupError("Selected universe does not exist.")
        char.universe_id = data.universe_id

    for field in (
        "full_name",
        "first_name",
        "last_name",
        "species",
        "gender",
        "age",
        "date_of_birth",
        "place_of_birth",
        "original_location",
        "current_location",
        "category",
        "original_status",
        "status",
        "importance",
        "canon_status",
        "short_description",
    ):
        val = getattr(data, field)
        if val is not None:
            setattr(char, field, val.strip() if isinstance(val, str) else val)

    if data.is_mystery is not None:
        char.is_mystery = data.is_mystery

    char.updated_at = utc_now()
    db.commit()
    return get_character_full(db, character_id)


def delete_character(db: Session, character_id: int) -> dict | None:
    char = db.get(Character, character_id)
    if char is None:
        return None
    name = char.full_name
    img = char.profile_image_path
    db.delete(char)
    db.commit()
    delete_cover_image_file(img)
    return {"deleted_character_id": character_id, "deleted_character_name": name, "message": f"Deleted character '{name}'."}


def set_character_image(db: Session, character_id: int, filename: str | None, content: bytes) -> CharacterFullRead | None:
    char = db.get(Character, character_id)
    if char is None:
        return None
    old_path = char.profile_image_path
    new_path = validate_and_save_cover_image(filename, content)
    char.profile_image_path = new_path
    char.updated_at = utc_now()
    db.commit()
    if old_path and old_path != new_path:
        delete_cover_image_file(old_path)
    return get_character_full(db, character_id)


def remove_character_image(db: Session, character_id: int) -> CharacterFullRead | None:
    char = db.get(Character, character_id)
    if char is None:
        return None
    old_path = char.profile_image_path
    char.profile_image_path = None
    char.updated_at = utc_now()
    db.commit()
    delete_cover_image_file(old_path)
    return get_character_full(db, character_id)


def _touch_char(db: Session, character_id: int) -> Character:
    char = db.get(Character, character_id)
    if char is None:
        raise LookupError("Character not found.")
    char.updated_at = utc_now()
    return char


# ---------- 1-to-1 section upserts ----------

def save_appearance(db: Session, character_id: int, data: AppearanceSchema) -> AppearanceSchema:
    _touch_char(db, character_id)
    row = db.scalar(select(CharacterAppearance).where(CharacterAppearance.character_id == character_id))
    if row is None:
        row = CharacterAppearance(character_id=character_id)
        db.add(row)
    for f in ("height", "weight", "body_type", "skin_tone", "hair_colour", "hair_style", "eye_colour",
              "facial_features", "distinguishing_marks", "scars", "tattoos", "clothing_style",
              "accessories", "general_description"):
        setattr(row, f, getattr(data, f))
    row.custom_notes_json = json.dumps([n.model_dump() for n in data.custom_notes], ensure_ascii=False)
    row.updated_at = utc_now()
    db.commit()
    return _to_appearance(row)


def save_personality(db: Session, character_id: int, data: PersonalitySchema) -> PersonalitySchema:
    _touch_char(db, character_id)
    row = db.scalar(select(CharacterPersonality).where(CharacterPersonality.character_id == character_id))
    if row is None:
        row = CharacterPersonality(character_id=character_id)
        db.add(row)
    for f in PERSONALITY_LIST_FIELDS:
        setattr(row, f"{f}_json", _dumps_list(getattr(data, f)))
    row.moral_alignment = data.moral_alignment
    row.temperament = data.temperament
    row.detailed_description = data.detailed_description
    row.updated_at = utc_now()
    db.commit()
    return _to_personality(row)


def save_psychology(db: Session, character_id: int, data: PsychologySchema) -> PsychologySchema:
    _touch_char(db, character_id)
    row = db.scalar(select(CharacterPsychology).where(CharacterPsychology.character_id == character_id))
    if row is None:
        row = CharacterPsychology(character_id=character_id)
        db.add(row)
    for f in ("decision_making_style", "reaction_under_pressure", "response_to_danger",
              "response_to_betrayal", "response_to_authority", "attitude_towards_power",
              "attitude_towards_death", "attitude_towards_relationships", "social_behaviour",
              "conflict_resolution_style", "emotional_expression", "psychological_vulnerabilities", "notes"):
        setattr(row, f, getattr(data, f))
    row.updated_at = utc_now()
    db.commit()
    return _to_psychology(row)


def save_background(db: Session, character_id: int, data: BackgroundSchema) -> BackgroundSchema:
    _touch_char(db, character_id)
    row = db.scalar(select(CharacterBackground).where(CharacterBackground.character_id == character_id))
    if row is None:
        row = CharacterBackground(character_id=character_id)
        db.add(row)
    for f in ("childhood", "family_background", "education_training", "childhood_events",
              "past_experiences", "major_achievements", "major_failures", "traumatic_experiences",
              "previous_affiliations", "previous_occupations", "significant_historical_events",
              "personal_history_summary", "biography"):
        setattr(row, f, getattr(data, f))
    row.updated_at = utc_now()
    db.commit()
    return _to_background(row)


def save_dialogue_profile(db: Session, character_id: int, data: DialogueProfileSchema) -> DialogueProfileSchema:
    _touch_char(db, character_id)
    row = db.scalar(select(CharacterDialogueProfile).where(CharacterDialogueProfile.character_id == character_id))
    if row is None:
        row = CharacterDialogueProfile(character_id=character_id)
        db.add(row)
    for f in DIALOGUE_LIST_FIELDS:
        setattr(row, f"{f}_json", _dumps_list(getattr(data, f)))
    for f in ("speaking_style", "vocabulary_complexity", "sentence_length", "tone", "accent_dialect",
              "humour_style", "argument_behaviour", "emotional_conversation_behaviour", "lying_behaviour",
              "authority_speech_behaviour", "friend_speech_behaviour"):
        setattr(row, f, getattr(data, f))
    row.updated_at = utc_now()
    db.commit()
    return _to_dialogue_profile(row)


def save_goals(db: Session, character_id: int, data: GoalSchema) -> GoalSchema:
    _touch_char(db, character_id)
    row = db.scalar(select(CharacterGoal).where(CharacterGoal.character_id == character_id))
    if row is None:
        row = CharacterGoal(character_id=character_id)
        db.add(row)
    row.primary_goal = data.primary_goal
    row.secondary_goals_json = _dumps_list(data.secondary_goals)
    for f in ("long_term_ambitions", "short_term_objectives", "personal_mission", "wants", "needs",
              "obstacles", "willing_to_sacrifice"):
        setattr(row, f, getattr(data, f))
    row.updated_at = utc_now()
    db.commit()
    return _to_goals(row)


# ---------- 1-to-many child CRUD ----------

def add_alias(db: Session, character_id: int, data: AliasCreate) -> AliasRead:
    _touch_char(db, character_id)
    row = CharacterAlias(character_id=character_id, alias_type=data.alias_type, value=data.value, notes=data.notes, is_secret=data.is_secret, created_at=utc_now())
    db.add(row)
    db.commit()
    db.refresh(row)
    return AliasRead.model_validate(row)


def delete_alias(db: Session, character_id: int, alias_id: int) -> bool:
    row = db.scalar(select(CharacterAlias).where(CharacterAlias.id == alias_id, CharacterAlias.character_id == character_id))
    if row is None:
        return False
    db.delete(row)
    _touch_char(db, character_id)
    db.commit()
    return True


def add_ability(db: Session, character_id: int, data: AbilityCreate) -> AbilityRead:
    _touch_char(db, character_id)
    now = utc_now()
    row = CharacterAbility(character_id=character_id, created_at=now, updated_at=now, **data.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return AbilityRead.model_validate(row)


def update_ability(db: Session, character_id: int, ability_id: int, data: AbilityUpdate) -> AbilityRead | None:
    row = db.scalar(select(CharacterAbility).where(CharacterAbility.id == ability_id, CharacterAbility.character_id == character_id))
    if row is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(row, k, v)
    row.updated_at = utc_now()
    _touch_char(db, character_id)
    db.commit()
    db.refresh(row)
    return AbilityRead.model_validate(row)


def delete_ability(db: Session, character_id: int, ability_id: int) -> bool:
    row = db.scalar(select(CharacterAbility).where(CharacterAbility.id == ability_id, CharacterAbility.character_id == character_id))
    if row is None:
        return False
    db.delete(row)
    _touch_char(db, character_id)
    db.commit()
    return True


def add_skill(db: Session, character_id: int, data: SkillCreate) -> SkillRead:
    _touch_char(db, character_id)
    now = utc_now()
    row = CharacterSkill(character_id=character_id, created_at=now, updated_at=now, **data.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return SkillRead.model_validate(row)


def update_skill(db: Session, character_id: int, skill_id: int, data: SkillUpdate) -> SkillRead | None:
    row = db.scalar(select(CharacterSkill).where(CharacterSkill.id == skill_id, CharacterSkill.character_id == character_id))
    if row is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(row, k, v)
    row.updated_at = utc_now()
    _touch_char(db, character_id)
    db.commit()
    db.refresh(row)
    return SkillRead.model_validate(row)


def delete_skill(db: Session, character_id: int, skill_id: int) -> bool:
    row = db.scalar(select(CharacterSkill).where(CharacterSkill.id == skill_id, CharacterSkill.character_id == character_id))
    if row is None:
        return False
    db.delete(row)
    _touch_char(db, character_id)
    db.commit()
    return True


def add_dialogue_sample(db: Session, character_id: int, data: DialogueSampleCreate) -> DialogueSampleRead:
    _touch_char(db, character_id)
    now = utc_now()
    row = CharacterDialogueSample(character_id=character_id, created_at=now, updated_at=now, **data.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return DialogueSampleRead.model_validate(row)


def update_dialogue_sample(db: Session, character_id: int, sample_id: int, data: DialogueSampleUpdate) -> DialogueSampleRead | None:
    row = db.scalar(select(CharacterDialogueSample).where(CharacterDialogueSample.id == sample_id, CharacterDialogueSample.character_id == character_id))
    if row is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(row, k, v)
    row.updated_at = utc_now()
    _touch_char(db, character_id)
    db.commit()
    db.refresh(row)
    return DialogueSampleRead.model_validate(row)


def delete_dialogue_sample(db: Session, character_id: int, sample_id: int) -> bool:
    row = db.scalar(select(CharacterDialogueSample).where(CharacterDialogueSample.id == sample_id, CharacterDialogueSample.character_id == character_id))
    if row is None:
        return False
    db.delete(row)
    _touch_char(db, character_id)
    db.commit()
    return True


def add_development(db: Session, character_id: int, data: DevelopmentCreate) -> DevelopmentRead:
    _touch_char(db, character_id)
    now = utc_now()
    row = CharacterDevelopment(character_id=character_id, created_at=now, updated_at=now, **data.model_dump())
    db.add(row)
    db.commit()
    reloaded = db.scalar(
        select(CharacterDevelopment)
        .options(
            joinedload(CharacterDevelopment.universe),
            joinedload(CharacterDevelopment.series),
            joinedload(CharacterDevelopment.project),
            joinedload(CharacterDevelopment.part),
        )
        .where(CharacterDevelopment.id == row.id)
    )
    return _to_dev_read(reloaded)  # type: ignore[arg-type]


def update_development(db: Session, character_id: int, dev_id: int, data: DevelopmentUpdate) -> DevelopmentRead | None:
    row = db.scalar(select(CharacterDevelopment).where(CharacterDevelopment.id == dev_id, CharacterDevelopment.character_id == character_id))
    if row is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        if v is not None:
            setattr(row, k, v)
    row.updated_at = utc_now()
    _touch_char(db, character_id)
    db.commit()
    reloaded = db.scalar(
        select(CharacterDevelopment)
        .options(
            joinedload(CharacterDevelopment.universe),
            joinedload(CharacterDevelopment.series),
            joinedload(CharacterDevelopment.project),
            joinedload(CharacterDevelopment.part),
        )
        .where(CharacterDevelopment.id == row.id)
    )
    return _to_dev_read(reloaded)  # type: ignore[arg-type]


def delete_development(db: Session, character_id: int, dev_id: int) -> bool:
    row = db.scalar(select(CharacterDevelopment).where(CharacterDevelopment.id == dev_id, CharacterDevelopment.character_id == character_id))
    if row is None:
        return False
    db.delete(row)
    _touch_char(db, character_id)
    db.commit()
    return True


def add_association(db: Session, character_id: int, data: AssociationCreate) -> AssociationRead:
    _touch_char(db, character_id)
    if not data.series_id and not data.project_id:
        raise ValueError("Select a series or project to associate with this character.")

    series_id = data.series_id
    if data.project_id is not None:
        proj = db.get(Project, data.project_id)
        if proj is None:
            raise LookupError("Project not found.")
        if series_id is None and proj.series_id is not None:
            series_id = proj.series_id
        existing = db.scalar(
            select(CharacterProjectAssociation).where(
                CharacterProjectAssociation.character_id == character_id,
                CharacterProjectAssociation.project_id == data.project_id,
            )
        )
        if existing is not None:
            raise ValueError("This character is already associated with that project.")
    elif series_id is not None:
        if db.get(Series, series_id) is None:
            raise LookupError("Series not found.")
        existing = db.scalar(
            select(CharacterProjectAssociation).where(
                CharacterProjectAssociation.character_id == character_id,
                CharacterProjectAssociation.series_id == series_id,
                CharacterProjectAssociation.project_id.is_(None),
            )
        )
        if existing is not None:
            raise ValueError("This character is already associated with that series.")

    row = CharacterProjectAssociation(
        character_id=character_id,
        series_id=series_id,
        project_id=data.project_id,
        role_note=data.role_note.strip(),
        appearance_note=data.appearance_note.strip(),
        created_at=utc_now(),
    )
    db.add(row)
    db.commit()
    reloaded = db.scalar(
        select(CharacterProjectAssociation)
        .options(
            joinedload(CharacterProjectAssociation.series),
            joinedload(CharacterProjectAssociation.project),
        )
        .where(CharacterProjectAssociation.id == row.id)
    )
    return _to_assoc_read(reloaded)  # type: ignore[arg-type]


def delete_association(db: Session, character_id: int, assoc_id: int) -> bool:
    row = db.scalar(
        select(CharacterProjectAssociation).where(
            CharacterProjectAssociation.id == assoc_id,
            CharacterProjectAssociation.character_id == character_id,
        )
    )
    if row is None:
        return False
    db.delete(row)
    _touch_char(db, character_id)
    db.commit()
    return True
