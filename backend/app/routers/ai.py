"""REST API endpoints for Storyverse V1.0: Master AI Integration Ready."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.orm import Session

import app.config as config
from app.database import get_db
from app.models.ai import AIMessage, AISession, CharacterAIProfile
from app.services import ai_service
from app.services.ai_providers import ProviderError
from app.utils.time_utils import utc_now

router = APIRouter(prefix="/api/ai", tags=["Master AI Integration"])


class ProposalDecideRequest(BaseModel):
    decision: str  # "approved" | "rejected"
    confirm: bool = False
    note: str = ""


class SessionCreateRequest(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    mode: str = "master_ai"
    universe_id: int | None = None
    project_id: int | None = None
    chapter_id: int | None = None
    scene_id: int | None = None
    is_non_canon: bool = True
    notes: str = ""


@router.get("/meta")
def get_ai_meta() -> dict[str, Any]:
    return {
        "providers": list(config.AI_PROVIDERS),
        "generation_modes": list(config.AI_GENERATION_MODES),
        "character_modes": list(config.AI_CHARACTER_MODES),
        "proposal_types": list(config.AI_PROPOSAL_TYPES),
        "hardware_guidance": config.AI_MODEL_HARDWARE_GUIDANCE,
        "instruction_priority": ai_service.INSTRUCTION_PRIORITY,
    }


@router.get("/status")
def get_status(db: Session = Depends(get_db)) -> dict[str, Any]:
    return ai_service.check_provider_status(db)


@router.put("/config")
def save_config(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    cfg = ai_service.update_provider_config(db, payload)
    return {
        "id": cfg.id, "provider_type": cfg.provider_type, "base_url": cfg.base_url,
        "selected_model": cfg.selected_model, "context_window_tokens": cfg.context_window_tokens,
        "max_output_tokens": cfg.max_output_tokens, "temperature": cfg.temperature,
        "stream_enabled": cfg.stream_enabled, "external_consent_given": cfg.external_consent_given,
    }


@router.post("/context-package")
def build_context(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    return ai_service.build_context_package(
        db,
        task_label=str(payload.get("task_label") or "Context preview"),
        mode=str(payload.get("mode") or "master_ai"),
        character_ids=payload.get("character_ids") or [],
        location_id=payload.get("location_id"),
        chapter_id=payload.get("chapter_id"),
        scene_id=payload.get("scene_id"),
        lore_ids=payload.get("lore_ids") or [],
        event_ids=payload.get("event_ids") or [],
        author_instructions=str(payload.get("author_instructions") or ""),
        context_limit_tokens=payload.get("context_limit_tokens"),
        is_non_canon=bool(payload.get("is_non_canon", False)),
    )


@router.get("/characters/{character_id}/profile")
def compile_char_profile(
    character_id: int,
    behavior_mode: str = Query(default="Normal Dialogue"),
    save_label: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    try:
        return ai_service.compile_character_ai_profile(db, character_id, behavior_mode=behavior_mode, save_label=save_label)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/characters/{character_id}/knowledge-firewall")
def get_firewall(character_id: int, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return ai_service.build_character_knowledge_firewall(db, character_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/characters/{character_id}/saved-profiles")
def list_saved_profiles(character_id: int, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(CharacterAIProfile).where(CharacterAIProfile.character_id == character_id).order_by(CharacterAIProfile.id.desc())).all()
    return [{"id": r.id, "label": r.label, "behavior_mode": r.behavior_mode, "compiled_instruction": r.compiled_instruction, "created_at": r.created_at.isoformat()} for r in rows]


@router.post("/generate")
def generate(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return ai_service.run_generation(db, payload)
    except ProviderError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


# ==================== SESSIONS ====================


@router.get("/sessions")
def list_sessions(db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(AISession).order_by(AISession.updated_at.desc())).all()
    return [{"id": s.id, "name": s.name, "mode": s.mode, "is_non_canon": s.is_non_canon, "chapter_id": s.chapter_id, "updated_at": s.updated_at.isoformat()} for s in rows]


@router.post("/sessions", status_code=201)
def create_session(req: SessionCreateRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    now = utc_now()
    s = AISession(**req.model_dump(), created_at=now, updated_at=now)
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id, "name": s.name, "mode": s.mode, "is_non_canon": s.is_non_canon, "updated_at": s.updated_at.isoformat()}


@router.get("/sessions/{session_id}/messages")
def list_messages(session_id: int, db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    rows = db.scalars(select(AIMessage).where(AIMessage.session_id == session_id).order_by(AIMessage.id.asc())).all()
    return [{"id": m.id, "role": m.role, "provider_used": m.provider_used, "model_used": m.model_used, "content": m.content, "is_canon": m.is_canon, "created_at": m.created_at.isoformat()} for m in rows]


@router.delete("/sessions/{session_id}", status_code=204)
def delete_session(session_id: int, db: Session = Depends(get_db)):
    s = db.get(AISession, session_id)
    if s is None:
        raise HTTPException(status_code=404, detail="Session not found.")
    db.delete(s)
    db.commit()


# ==================== PROPOSALS & APPROVAL WRITE-BACK ====================


@router.get("/proposals")
def list_proposals(status: str = Query(default=""), db: Session = Depends(get_db)) -> list[dict[str, Any]]:
    return ai_service.list_proposals(db, status=status)


@router.post("/proposals", status_code=201)
def create_proposal(payload: dict[str, Any], db: Session = Depends(get_db)) -> dict[str, Any]:
    return ai_service.create_proposal(db, payload)


@router.post("/proposals/{proposal_id}/decide")
def decide_proposal(proposal_id: int, req: ProposalDecideRequest, db: Session = Depends(get_db)) -> dict[str, Any]:
    try:
        return ai_service.decide_proposal(db, proposal_id, decision=req.decision, confirm=req.confirm, note=req.note)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
