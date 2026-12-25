"""Character Studio REST API router (V0.3)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from sqlalchemy.orm import Session

from app.config import MAX_COVER_IMAGE_BYTES
from app.database import get_db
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
    CharacterUpdate,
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
from app.services import character_service

router = APIRouter(prefix="/api/characters", tags=["Character Studio"])


@router.get("", response_model=CharacterListResponse)
def list_characters(
    search: str | None = Query(default=None, max_length=200),
    universe_id: int | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: str | None = Query(default=None, alias="status"),
    species: str | None = Query(default=None),
    importance: str | None = Query(default=None),
    series_id: int | None = Query(default=None),
    project_id: int | None = Query(default=None),
    sort: str = Query(default="updated_desc"),
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: Session = Depends(get_db),
) -> CharacterListResponse:
    return character_service.list_characters(
        db,
        search=search,
        universe_id=universe_id,
        category=category,
        status=status_filter,
        species=species,
        importance=importance,
        series_id=series_id,
        project_id=project_id,
        sort=sort,
        limit=limit,
        offset=offset,
    )


@router.post("", response_model=CharacterFullRead, status_code=status.HTTP_201_CREATED)
def create_character(payload: CharacterCreate, db: Session = Depends(get_db)) -> CharacterFullRead:
    try:
        return character_service.create_character(db, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{character_id}", response_model=CharacterFullRead)
def get_character(
    character_id: int,
    touch: bool = Query(default=False),
    db: Session = Depends(get_db),
) -> CharacterFullRead:
    char = character_service.get_character_full(db, character_id, touch_accessed=touch)
    if char is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return char


@router.patch("/{character_id}", response_model=CharacterFullRead)
def update_character(
    character_id: int,
    payload: CharacterUpdate,
    db: Session = Depends(get_db),
) -> CharacterFullRead:
    try:
        char = character_service.update_character(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    if char is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return char


@router.delete("/{character_id}")
def delete_character(character_id: int, db: Session = Depends(get_db)) -> dict:
    res = character_service.delete_character(db, character_id)
    if res is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return res


@router.post("/{character_id}/image", response_model=CharacterFullRead)
async def upload_character_image(
    character_id: int,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> CharacterFullRead:
    content = await file.read(MAX_COVER_IMAGE_BYTES + 1)
    try:
        char = character_service.set_character_image(db, character_id, file.filename, content)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if char is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return char


@router.delete("/{character_id}/image", response_model=CharacterFullRead)
def remove_character_image(character_id: int, db: Session = Depends(get_db)) -> CharacterFullRead:
    char = character_service.remove_character_image(db, character_id)
    if char is None:
        raise HTTPException(status_code=404, detail="Character not found.")
    return char


# ---------- 1-to-1 section endpoints ----------

@router.put("/{character_id}/appearance", response_model=AppearanceSchema)
def put_appearance(character_id: int, payload: AppearanceSchema, db: Session = Depends(get_db)):
    try:
        return character_service.save_appearance(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/{character_id}/personality", response_model=PersonalitySchema)
def put_personality(character_id: int, payload: PersonalitySchema, db: Session = Depends(get_db)):
    try:
        return character_service.save_personality(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/{character_id}/psychology", response_model=PsychologySchema)
def put_psychology(character_id: int, payload: PsychologySchema, db: Session = Depends(get_db)):
    try:
        return character_service.save_psychology(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/{character_id}/background", response_model=BackgroundSchema)
def put_background(character_id: int, payload: BackgroundSchema, db: Session = Depends(get_db)):
    try:
        return character_service.save_background(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/{character_id}/dialogue-profile", response_model=DialogueProfileSchema)
def put_dialogue_profile(
    character_id: int, payload: DialogueProfileSchema, db: Session = Depends(get_db)
):
    try:
        return character_service.save_dialogue_profile(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("/{character_id}/goals", response_model=GoalSchema)
def put_goals(character_id: int, payload: GoalSchema, db: Session = Depends(get_db)):
    try:
        return character_service.save_goals(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


# ---------- 1-to-many child endpoints ----------

@router.post("/{character_id}/aliases", response_model=AliasRead, status_code=status.HTTP_201_CREATED)
def post_alias(character_id: int, payload: AliasCreate, db: Session = Depends(get_db)):
    try:
        return character_service.add_alias(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.delete("/{character_id}/aliases/{alias_id}")
def delete_alias(character_id: int, alias_id: int, db: Session = Depends(get_db)):
    if not character_service.delete_alias(db, character_id, alias_id):
        raise HTTPException(status_code=404, detail="Alias not found.")
    return {"message": "Alias removed."}


@router.post("/{character_id}/abilities", response_model=AbilityRead, status_code=status.HTTP_201_CREATED)
def post_ability(character_id: int, payload: AbilityCreate, db: Session = Depends(get_db)):
    try:
        return character_service.add_ability(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/{character_id}/abilities/{ability_id}", response_model=AbilityRead)
def patch_ability(
    character_id: int, ability_id: int, payload: AbilityUpdate, db: Session = Depends(get_db)
):
    row = character_service.update_ability(db, character_id, ability_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Ability not found.")
    return row


@router.delete("/{character_id}/abilities/{ability_id}")
def delete_ability(character_id: int, ability_id: int, db: Session = Depends(get_db)):
    if not character_service.delete_ability(db, character_id, ability_id):
        raise HTTPException(status_code=404, detail="Ability not found.")
    return {"message": "Ability deleted."}


@router.post("/{character_id}/skills", response_model=SkillRead, status_code=status.HTTP_201_CREATED)
def post_skill(character_id: int, payload: SkillCreate, db: Session = Depends(get_db)):
    try:
        return character_service.add_skill(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/{character_id}/skills/{skill_id}", response_model=SkillRead)
def patch_skill(
    character_id: int, skill_id: int, payload: SkillUpdate, db: Session = Depends(get_db)
):
    row = character_service.update_skill(db, character_id, skill_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Skill not found.")
    return row


@router.delete("/{character_id}/skills/{skill_id}")
def delete_skill(character_id: int, skill_id: int, db: Session = Depends(get_db)):
    if not character_service.delete_skill(db, character_id, skill_id):
        raise HTTPException(status_code=404, detail="Skill not found.")
    return {"message": "Skill deleted."}


@router.post(
    "/{character_id}/dialogue-samples",
    response_model=DialogueSampleRead,
    status_code=status.HTTP_201_CREATED,
)
def post_dialogue_sample(
    character_id: int, payload: DialogueSampleCreate, db: Session = Depends(get_db)
):
    try:
        return character_service.add_dialogue_sample(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/{character_id}/dialogue-samples/{sample_id}", response_model=DialogueSampleRead)
def patch_dialogue_sample(
    character_id: int, sample_id: int, payload: DialogueSampleUpdate, db: Session = Depends(get_db)
):
    row = character_service.update_dialogue_sample(db, character_id, sample_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Dialogue sample not found.")
    return row


@router.delete("/{character_id}/dialogue-samples/{sample_id}")
def delete_dialogue_sample(character_id: int, sample_id: int, db: Session = Depends(get_db)):
    if not character_service.delete_dialogue_sample(db, character_id, sample_id):
        raise HTTPException(status_code=404, detail="Dialogue sample not found.")
    return {"message": "Dialogue sample deleted."}


@router.post(
    "/{character_id}/development",
    response_model=DevelopmentRead,
    status_code=status.HTTP_201_CREATED,
)
def post_development(
    character_id: int, payload: DevelopmentCreate, db: Session = Depends(get_db)
):
    try:
        return character_service.add_development(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch("/{character_id}/development/{dev_id}", response_model=DevelopmentRead)
def patch_development(
    character_id: int, dev_id: int, payload: DevelopmentUpdate, db: Session = Depends(get_db)
):
    row = character_service.update_development(db, character_id, dev_id, payload)
    if row is None:
        raise HTTPException(status_code=404, detail="Development entry not found.")
    return row


@router.delete("/{character_id}/development/{dev_id}")
def delete_development(character_id: int, dev_id: int, db: Session = Depends(get_db)):
    if not character_service.delete_development(db, character_id, dev_id):
        raise HTTPException(status_code=404, detail="Development entry not found.")
    return {"message": "Development entry deleted."}


@router.post(
    "/{character_id}/associations",
    response_model=AssociationRead,
    status_code=status.HTTP_201_CREATED,
)
def post_association(
    character_id: int, payload: AssociationCreate, db: Session = Depends(get_db)
):
    try:
        return character_service.add_association(db, character_id, payload)
    except LookupError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.delete("/{character_id}/associations/{assoc_id}")
def delete_association(character_id: int, assoc_id: int, db: Session = Depends(get_db)):
    if not character_service.delete_association(db, character_id, assoc_id):
        raise HTTPException(status_code=404, detail="Association not found.")
    return {"message": "Association removed."}
