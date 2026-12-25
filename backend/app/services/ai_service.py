"""Core V1.0 AI Infrastructure Service:
- Provider configuration & live Ollama status
- Token-budgeted Context Retrieval Engine (NEVER dumps the whole DB)
- Character Knowledge Firewall (prevents secret leaks)
- Editable Character AI Behavior Profiles
- 5-Mode Master AI Orchestrator (author instructions #1 priority)
- Local AI Sessions (non-canon conversation memory)
- Controlled Approval & Canon Write-Back workflow
"""

from __future__ import annotations

import json
import math
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

import app.config as config
from app.models.ai import (
    AIApprovalHistory,
    AIContextPackage,
    AIContextSource,
    AIMessage,
    AIProposal,
    AIProviderConfig,
    AIRetrievalLog,
    AISession,
    CharacterAIProfile,
)
from app.models.character import Character
from app.models.lore import LoreEntry
from app.models.relationship import BloodlineMembership, CharacterRelationship
from app.models.story import Chapter, ChapterContent, ChapterTreatment, Scene, SceneParticipant, StoryEntityLink
from app.models.timeline import CharacterKnowledgeRecord, Event, EventParticipant
from app.models.world import Location
from app.schemas.lore import LoreCreate
from app.schemas.story import ChapterContentSchema, ChapterCreate, SceneCreate, StoryRevisionCreate
from app.schemas.timeline import EventCreate
from app.services import character_service, continuity_service, lore_service, story_service, timeline_service
from app.services.ai_providers import BaseAIProvider, ProviderError, get_provider
from app.utils.time_utils import utc_now

INSTRUCTION_PRIORITY = [
    "1. Explicit author instructions for the current task",
    "2. Confirmed canon and established story constraints",
    "3. Relevant character knowledge boundaries and established history",
    "4. Character personality, voice, and motivations",
    "5. Scene objectives and narrative context",
    "6. Creative improvisation (must be clearly labelled non-canon draft)",
]


def approx_tokens(text_val: str) -> int:
    """Honest approximate token estimate (~4 characters per token)."""
    if not text_val:
        return 0
    return max(1, math.ceil(len(text_val) / 4))


# ==================== PROVIDER SETTINGS ====================


def get_or_create_active_config(db: Session) -> AIProviderConfig:
    cfg = db.scalar(select(AIProviderConfig).where(AIProviderConfig.is_active.is_(True)).order_by(AIProviderConfig.id.asc()))
    if cfg is None:
        cfg = db.scalar(select(AIProviderConfig).order_by(AIProviderConfig.id.asc()))
    if cfg is None:
        cfg = AIProviderConfig(
            name="Local Ollama",
            provider_type="ollama",
            base_url=config.AI_DEFAULT_OLLAMA_URL,
            selected_model="",
            context_window_tokens=4096,
            max_output_tokens=1024,
            temperature=0.7,
            stream_enabled=False,
            is_active=True,
            external_consent_given=False,
            updated_at=utc_now(),
        )
        db.add(cfg)
        db.commit()
        db.refresh(cfg)
    return cfg


def update_provider_config(db: Session, payload: dict[str, Any]) -> AIProviderConfig:
    cfg = get_or_create_active_config(db)
    allowed = {
        "provider_type", "base_url", "selected_model", "context_window_tokens",
        "max_output_tokens", "temperature", "stream_enabled", "external_consent_given",
    }
    for k, v in payload.items():
        if k in allowed:
            setattr(cfg, k, v)
    cfg.updated_at = utc_now()
    db.commit()
    db.refresh(cfg)
    return cfg


def check_provider_status(db: Session) -> dict[str, Any]:
    cfg = get_or_create_active_config(db)
    prov = get_provider(cfg.provider_type, cfg.base_url, cfg.external_consent_given)
    status = prov.check_status()
    return {
        **status,
        "selected_model": cfg.selected_model,
        "context_window_tokens": cfg.context_window_tokens,
        "max_output_tokens": cfg.max_output_tokens,
        "temperature": cfg.temperature,
        "external_consent_given": cfg.external_consent_given,
        "hardware_guidance": config.AI_MODEL_HARDWARE_GUIDANCE,
    }


# ==================== CHARACTER AI PROFILE & KNOWLEDGE FIREWALL ====================


def build_character_knowledge_firewall(db: Session, character_id: int) -> dict[str, Any]:
    ch = db.get(Character, character_id)
    if ch is None:
        raise ValueError("Character not found.")
    known_records = list(db.scalars(select(CharacterKnowledgeRecord).where(CharacterKnowledgeRecord.character_id == character_id)).all())
    known_event_ids = {k.event_id for k in known_records if k.event_id is not None}

    knows: list[dict[str, Any]] = []
    misunderstands: list[dict[str, Any]] = []
    for k in known_records:
        entry = {
            "information": k.information_title,
            "how_learned": k.how_learned,
            "learned_date": k.learned_date_label,
            "accuracy": k.is_accurate,
            "completeness": k.completeness,
            "belief": k.character_belief,
        }
        if k.is_accurate in {"Inaccurate", "Partially Accurate"}:
            misunderstands.append(entry)
        else:
            knows.append(entry)

    # Events the character has NO knowledge record for — kept withheld from character voice!
    all_recent_events = list(db.scalars(select(Event).where(Event.universe_id == ch.universe_id).limit(20)).all())
    unknown_events = [
        {"event_id": ev.id, "name": ev.name, "reason": "No recorded knowledge acquisition for this character."}
        for ev in all_recent_events if ev.id not in known_event_ids
    ]
    return {
        "character_id": ch.id,
        "character_name": ch.full_name,
        "knows": knows,
        "misunderstands_or_partial": misunderstands,
        "withheld_unknown_events": unknown_events,
        "rule": "NEVER allow this character to speak about or act on items in 'withheld_unknown_events' or hidden author-only notes.",
    }


def compile_character_ai_profile(
    db: Session,
    character_id: int,
    behavior_mode: str = "Normal Dialogue",
    save_label: str | None = None,
) -> dict[str, Any]:
    full = character_service.get_character_full(db, character_id)
    if full is None:
        raise ValueError("Character not found.")
    firewall = build_character_knowledge_firewall(db, character_id)
    rels = []
    for r in db.scalars(select(CharacterRelationship).where(
        or_(CharacterRelationship.source_character_id == character_id, CharacterRelationship.target_character_id == character_id)
    ).limit(15)).all():
        other_id = r.target_character_id if r.source_character_id == character_id else r.source_character_id
        other = db.get(Character, other_id)
        lbl = r.relationship_type if r.source_character_id == character_id else (r.reverse_label or r.relationship_type)
        if other:
            rels.append(f"{lbl}: {other.full_name} ({r.status})")

    voice = full.dialogue_profile
    voice_lines = [
        f"Speaking style: {voice.speaking_style}" if voice.speaking_style else "",
        f"Tone: {voice.tone}" if voice.tone else "",
        f"Vocabulary: {voice.vocabulary_complexity}" if voice.vocabulary_complexity else "",
        f"Common phrases: {', '.join(voice.frequent_phrases)}" if voice.frequent_phrases else "",
        f"Avoids saying: {', '.join(voice.avoided_phrases)}" if voice.avoided_phrases else "",
    ]
    voice_summary = "\n".join(x for x in voice_lines if x) or "No custom dialogue style recorded yet."
    traits = ", ".join(full.personality.primary_traits) or "Unspecified"
    compiled = (
        f"CHARACTER: {full.full_name} ({full.category}, Status: {full.status}, Canon: {full.canon_status})\n"
        f"BEHAVIOR MODE: {behavior_mode}\n"
        f"PERSONALITY TRAITS: {traits}\n"
        f"PRIMARY GOAL: {full.goals.primary_goal or 'Unspecified'}\n"
        f"FEARS: {', '.join(full.personality.fears) or 'Unspecified'}\n"
        f"VOICE:\n{voice_summary}\n"
        f"KEY RELATIONSHIPS: {'; '.join(rels) or 'None recorded'}\n"
        f"KNOWN FACTS: {len(firewall['knows'])} confirmed, {len(firewall['misunderstands_or_partial'])} partial/inaccurate\n"
        f"KNOWLEDGE FIREWALL: Withhold {len(firewall['withheld_unknown_events'])} unlearned event(s)."
    )

    saved_id = None
    if save_label:
        prof = CharacterAIProfile(
            character_id=character_id, behavior_mode=behavior_mode,
            label=save_label, compiled_instruction=compiled,
            voice_notes=voice_summary,
            canon_restrictions=f"Must respect canon status '{full.canon_status}' and knowledge firewall.",
            is_author_edited=False, created_at=utc_now(), updated_at=utc_now(),
        )
        db.add(prof)
        db.commit()
        db.refresh(prof)
        saved_id = prof.id

    return {
        "saved_profile_id": saved_id,
        "character_id": character_id,
        "character_name": full.full_name,
        "behavior_mode": behavior_mode,
        "compiled_instruction": compiled,
        "knowledge_firewall": firewall,
        "approx_tokens": approx_tokens(compiled),
        "is_token_estimate_approx": True,
    }


# ==================== CONTEXT RETRIEVAL ENGINE ====================


def build_context_package(
    db: Session,
    task_label: str,
    mode: str = "master_ai",
    character_ids: list[int] | None = None,
    location_id: int | None = None,
    chapter_id: int | None = None,
    scene_id: int | None = None,
    lore_ids: list[int] | None = None,
    event_ids: list[int] | None = None,
    author_instructions: str = "",
    context_limit_tokens: int | None = None,
    is_non_canon: bool = False,
) -> dict[str, Any]:
    cfg = get_or_create_active_config(db)
    limit_tok = context_limit_tokens or cfg.context_window_tokens

    sources: list[dict[str, Any]] = []
    missing_info: list[str] = []
    sections: dict[str, Any] = {
        "instruction_priority": INSTRUCTION_PRIORITY,
        "author_instructions": author_instructions,
        "is_non_canon": is_non_canon,
        "characters": [],
        "relationships": [],
        "location": None,
        "lore": [],
        "events": [],
        "chapter_context": None,
        "continuity_warnings": [],
    }

    char_ids = list(dict.fromkeys(character_ids or []))
    for cid in char_ids:
        try:
            cp = compile_character_ai_profile(db, cid)
            sections["characters"].append(cp)
            sources.append({
                "entity_type": "character", "entity_id": cid, "entity_label": cp["character_name"],
                "canon_status": "Canonical Profile", "approx_tokens": cp["approx_tokens"], "priority": 1,
            })
        except ValueError:
            missing_info.append(f"Character #{cid} not found.")

    # Relationships between participating characters
    if len(char_ids) >= 2:
        for r in db.scalars(select(CharacterRelationship).where(
            CharacterRelationship.source_character_id.in_(char_ids),
            CharacterRelationship.target_character_id.in_(char_ids),
        )).all():
            a, b = db.get(Character, r.source_character_id), db.get(Character, r.target_character_id)
            if a and b:
                txt = f"{a.full_name} → {r.relationship_type} → {b.full_name} ({r.status})"
                sections["relationships"].append(txt)
                sources.append({
                    "entity_type": "relationship", "entity_id": r.id, "entity_label": txt,
                    "canon_status": r.canon_status, "approx_tokens": approx_tokens(txt), "priority": 2,
                })

    if location_id:
        loc = db.get(Location, location_id)
        if loc:
            txt = f"{loc.name} ({loc.location_type}): {loc.short_summary or loc.description[:400]}"
            sections["location"] = {"id": loc.id, "name": loc.name, "type": loc.location_type, "canon_status": loc.canon_status, "summary": txt}
            sources.append({"entity_type": "location", "entity_id": loc.id, "entity_label": loc.name, "canon_status": loc.canon_status, "approx_tokens": approx_tokens(txt), "priority": 2})
        else:
            missing_info.append(f"Location #{location_id} not found.")

    for lid in dict.fromkeys(lore_ids or []):
        le = db.get(LoreEntry, lid)
        if le:
            txt = f"{le.name} [{le.category}, {le.canon_status}]: {le.short_summary or le.description[:350]}"
            sections["lore"].append(txt)
            sources.append({"entity_type": "lore", "entity_id": le.id, "entity_label": le.name, "canon_status": le.canon_status, "approx_tokens": approx_tokens(txt), "priority": 3})

    for eid in dict.fromkeys(event_ids or []):
        ev = db.get(Event, eid)
        if ev:
            txt = f"{ev.name} ({ev.primary_date_label or ev.date_precision}): {ev.description[:280]}"
            sections["events"].append(txt)
            sources.append({"entity_type": "event", "entity_id": ev.id, "entity_label": ev.name, "canon_status": ev.canon_status, "approx_tokens": approx_tokens(txt), "priority": 3})

    if chapter_id:
        ch = story_service.get_chapter_detail(db, chapter_id)
        if ch:
            sections["chapter_context"] = {
                "chapter_id": ch.id, "title": ch.title, "chapter_number": ch.chapter_number,
                "synopsis": ch.content.synopsis, "treatment": ch.treatment.one_paragraph_outline,
                "pov_mode": ch.pov_mode, "tense": ch.tense,
            }
            cont = story_service.get_chapter_continuity(db, chapter_id)
            if cont:
                sections["continuity_warnings"] = [w.model_dump() for w in cont.warnings]
            txt = json.dumps(sections["chapter_context"])
            sources.append({"entity_type": "chapter", "entity_id": ch.id, "entity_label": ch.title, "canon_status": ch.canon_status, "approx_tokens": approx_tokens(txt), "priority": 2})

    serialized = json.dumps(sections, ensure_ascii=False)
    total_tok = approx_tokens(serialized)
    over_budget = total_tok > limit_tok

    if over_budget:
        top_sources = sorted(sources, key=lambda x: x["approx_tokens"], reverse=True)[:3]
        missing_info.append(
            f"Context exceeds budget ({total_tok} approx tokens > {limit_tok}). Largest items: "
            + ", ".join(f"{s['entity_label']} (~{s['approx_tokens']})" for s in top_sources)
            + ". Nothing was silently dropped — reduce scope or raise context limit."
        )

    now = utc_now()
    pkg = AIContextPackage(
        task_label=task_label, mode=mode, context_limit_tokens=limit_tok,
        estimated_tokens=total_tok, is_token_estimate_approx=True, over_budget=over_budget,
        package_json=serialized, missing_info_json=json.dumps(missing_info, ensure_ascii=False),
        created_at=now,
    )
    db.add(pkg)
    db.flush()
    for s in sources:
        db.add(AIContextSource(package_id=pkg.id, **s))
    db.add(AIRetrievalLog(endpoint="build_context_package", summary=f"{mode}: {task_label[:120]}", approx_tokens=total_tok, created_at=now))
    db.commit()
    db.refresh(pkg)
    return {
        "package_id": pkg.id,
        "task_label": task_label,
        "mode": mode,
        "context_limit_tokens": limit_tok,
        "estimated_tokens": total_tok,
        "is_token_estimate_approx": True,
        "over_budget": over_budget,
        "sections": sections,
        "sources": sources,
        "missing_info": missing_info,
        "created_at": pkg.created_at.isoformat(),
    }


def _build_master_system_prompt(mode: str, is_non_canon: bool) -> str:
    label = "NON-CANON ALTERNATE OUTPUT" if is_non_canon else "PROPOSED DRAFT (NOT CANON UNTIL AUTHOR APPROVES)"
    return (
        f"You are the Storyverse Master AI Orchestrator operating in mode '{mode}'.\n"
        f"OUTPUT LABEL: {label}.\n"
        "INSTRUCTION PRIORITY:\n" + "\n".join(INSTRUCTION_PRIORITY) + "\n\n"
        "RULES:\n"
        "- Never invent confirmed canon facts that contradict provided records.\n"
        "- Respect EVERY character's individual Knowledge Firewall; never let a character speak about secrets/events withheld from them.\n"
        "- Keep distinct character voices, vocabulary, and motivations. Not every character must speak in every beat.\n"
        "- Do not overwrite existing canon; output is a draft for author review."
    )


def run_generation(
    db: Session,
    payload: dict[str, Any],
    provider_override: BaseAIProvider | None = None,
) -> dict[str, Any]:
    cfg = get_or_create_active_config(db)
    mode = payload.get("mode", "master_ai")
    is_non_canon = bool(payload.get("is_non_canon", False))
    instructions = str(payload.get("author_instructions", "")).strip()

    pkg = build_context_package(
        db,
        task_label=payload.get("task_label") or f"{mode} generation",
        mode=mode,
        character_ids=payload.get("character_ids") or [],
        location_id=payload.get("location_id"),
        chapter_id=payload.get("chapter_id"),
        scene_id=payload.get("scene_id"),
        lore_ids=payload.get("lore_ids") or [],
        event_ids=payload.get("event_ids") or [],
        author_instructions=instructions,
        context_limit_tokens=cfg.context_window_tokens,
        is_non_canon=is_non_canon,
    )
    sys_prompt = _build_master_system_prompt(mode, is_non_canon)
    prompt = f"CONTEXT PACKAGE:\n{json.dumps(pkg['sections'], ensure_ascii=False, indent=2)}\n\nAUTHOR TASK:\n{instructions}"

    prov = provider_override or get_provider(cfg.provider_type, cfg.base_url, cfg.external_consent_given)
    result = prov.generate(
        prompt=prompt, system_prompt=sys_prompt,
        model=cfg.selected_model, temperature=cfg.temperature, max_tokens=cfg.max_output_tokens,
    )

    session_id = payload.get("session_id")
    if session_id and db.get(AISession, session_id):
        now = utc_now()
        db.add(AIMessage(session_id=session_id, role="user", content=instructions, is_canon=False, estimated_tokens=approx_tokens(instructions), created_at=now))
        db.add(AIMessage(
            session_id=session_id, role="assistant", provider_used=result.get("provider", ""),
            model_used=result.get("model", ""), content=result.get("text", ""),
            is_canon=False, estimated_tokens=approx_tokens(result.get("text", "")), created_at=now,
        ))
        db.commit()

    return {
        "is_canon": False,
        "canon_label": "NON-CANON" if is_non_canon else "DRAFT — REQUIRES AUTHOR APPROVAL",
        "provider": result.get("provider"),
        "model": result.get("model"),
        "generated_text": result.get("text", ""),
        "context_package": pkg,
    }


# ==================== SESSIONS & APPROVAL WRITE-BACK ====================


def create_proposal(db: Session, payload: dict[str, Any]) -> dict[str, Any]:
    now = utc_now()
    prop = AIProposal(
        session_id=payload.get("session_id"),
        proposal_type=payload.get("proposal_type", "save_draft"),
        target_entity_type=payload.get("target_entity_type", ""),
        target_entity_id=payload.get("target_entity_id"),
        title=str(payload.get("title", "AI Draft Proposal")).strip(),
        proposed_content=str(payload.get("proposed_content", "")),
        proposed_metadata_json=json.dumps(payload.get("proposed_metadata") or {}, ensure_ascii=False),
        is_non_canon=bool(payload.get("is_non_canon", False)),
        status="pending",
        continuity_note=str(payload.get("continuity_note", "")),
        created_at=now, updated_at=now,
    )
    db.add(prop)
    db.flush()
    db.add(AIApprovalHistory(proposal_id=prop.id, decision="submitted", note="Submitted for author review.", created_at=now))
    db.commit()
    db.refresh(prop)
    return _proposal_to_dict(db, prop)


def _proposal_to_dict(db: Session, p: AIProposal) -> dict[str, Any]:
    hist = [{"id": h.id, "decision": h.decision, "note": h.note, "applied_entity_type": h.applied_entity_type, "applied_entity_id": h.applied_entity_id, "created_at": h.created_at.isoformat()}
            for h in db.scalars(select(AIApprovalHistory).where(AIApprovalHistory.proposal_id == p.id).order_by(AIApprovalHistory.id.desc())).all()]
    return {
        "id": p.id, "session_id": p.session_id, "proposal_type": p.proposal_type,
        "target_entity_type": p.target_entity_type, "target_entity_id": p.target_entity_id,
        "title": p.title, "proposed_content": p.proposed_content,
        "proposed_metadata": json.loads(p.proposed_metadata_json or "{}"),
        "is_non_canon": p.is_non_canon, "status": p.status, "continuity_note": p.continuity_note,
        "history": hist, "created_at": p.created_at.isoformat(), "updated_at": p.updated_at.isoformat(),
    }


def list_proposals(db: Session, status: str = "") -> list[dict[str, Any]]:
    stmt = select(AIProposal)
    if status:
        stmt = stmt.where(AIProposal.status == status)
    return [_proposal_to_dict(db, p) for p in db.scalars(stmt.order_by(AIProposal.id.desc())).all()]


def decide_proposal(db: Session, proposal_id: int, decision: str, confirm: bool, note: str = "") -> dict[str, Any]:
    prop = db.get(AIProposal, proposal_id)
    if prop is None:
        raise ValueError("Proposal not found.")
    if decision not in {"approved", "rejected"}:
        raise ValueError("Decision must be 'approved' or 'rejected'.")
    if decision == "approved" and not confirm:
        raise ValueError("Explicit author confirmation (confirm=true) is required to apply a proposal to Storyverse.")

    applied_type = ""
    applied_id: int | None = None
    now = utc_now()
    if decision == "approved":
        meta = json.loads(prop.proposed_metadata_json or "{}")
        if prop.proposal_type == "create_scene" and prop.target_entity_id:
            sc = story_service.create_scene(db, prop.target_entity_id, SceneCreate(title=prop.title, draft_text=prop.proposed_content))
            applied_type, applied_id = "scene", sc.id
        elif prop.proposal_type == "add_to_chapter" and prop.target_entity_id:
            # Archive existing draft BEFORE appending AI-approved prose!
            story_service.save_revision(db, StoryRevisionCreate(scope_type="chapter", scope_id=prop.target_entity_id, revision_label="Pre-AI-approval backup"))
            ch = story_service.get_chapter_detail(db, prop.target_entity_id)
            if ch:
                merged = ((ch.content.prose_text or "") + "\n\n" + prop.proposed_content).strip()
                story_service.save_chapter_content(db, ch.id, ChapterContentSchema(synopsis=ch.content.synopsis, prose_text=merged, prose_html=f"<p>{merged.replace(chr(10), '<br>')}</p>"))
                applied_type, applied_id = "chapter", ch.id
        elif prop.proposal_type == "propose_lore":
            le = lore_service.create_lore(db, LoreCreate(name=prop.title, category=meta.get("category", "Power System"), description=prop.proposed_content, canon_status="Provisional Canon"))
            applied_type, applied_id = "lore", le.id
        elif prop.proposal_type == "propose_event":
            ev = timeline_service.create_event(db, EventCreate(name=prop.title, description=prop.proposed_content, canon_status="Provisional Canon"))
            applied_type, applied_id = "event", ev.id

    prop.status = decision
    prop.updated_at = now
    db.add(AIApprovalHistory(proposal_id=prop.id, decision=decision, note=note, applied_entity_type=applied_type, applied_entity_id=applied_id, created_at=now))
    db.commit()
    db.refresh(prop)
    return _proposal_to_dict(db, prop)
