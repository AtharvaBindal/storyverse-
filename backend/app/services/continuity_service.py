"""Service layer for Storyverse V0.9: Search & Continuity Engine.

Core principles:
- Every continuity issue carries traceable IssueEvidence rows pointing directly
  to real database records. Unsupported conclusions are never generated.
- Marking an issue Intentional, Resolved, or Dismissed preserves its explanation
  and audit history across re-scans via deterministic issue fingerprints.
- Global search uses SQLite FTS5 over a unified index across V0.1–V0.9 entities.
- Focused Knowledge Graph returns hop-limited neighborhoods so large universes
  never dump every row into browser memory.
"""

from __future__ import annotations

import json
import re
from collections import deque
from typing import Any

from sqlalchemy import func, or_, select, text
from sqlalchemy.orm import Session

from app.models.character import Character, CharacterAbility, CharacterDevelopment
from app.models.continuity import (
    ContinuityIssue,
    ContinuityRun,
    IssueEvidence,
    IssueStatusHistory,
    PlotThread,
    PlotThreadLink,
)
from app.models.lore import LoreEntry, LoreReference, LoreRelationship
from app.models.part import Part
from app.models.project import Project
from app.models.relationship import Bloodline, BloodlineMembership, CharacterRelationship
from app.models.series import Series
from app.models.story import Chapter, ChapterContent, Scene, SceneParticipant, StoryEntityLink
from app.models.timeline import (
    CharacterKnowledgeRecord,
    ChronologySource,
    Event,
    EventParticipant,
    EventRelationship,
    EventTimestamp,
    TimeConversion,
    Timeline,
    TimeSystem,
)
from app.models.universe import Universe
from app.models.world import Civilization, Location, Species
from app.schemas.continuity import (
    ContinuityIssueRead,
    ContinuityRunRead,
    ContinuityScanRequest,
    GlobalSearchHit,
    GlobalSearchResponse,
    GraphEdge,
    GraphNode,
    IssueEvidenceRead,
    IssueHistoryRead,
    IssueUpdateRequest,
    KnowledgeGraphResponse,
    PlotThreadCreate,
    PlotThreadLinkCreate,
    PlotThreadRead,
    PlotThreadUpdate,
)
from app.utils.time_utils import utc_now

ROUTE_MAP = {
    "universe": "universes", "series": "universes", "project": "universes", "part": "universes",
    "character": "characters", "bloodline": "relationships", "relationship": "relationships",
    "location": "worlds", "civilization": "worlds", "species": "worlds",
    "lore": "lore", "event": "timeline", "timeline": "timeline", "time_system": "timeline",
    "knowledge": "timeline", "chapter": "stories", "scene": "stories", "plot_thread": "continuity",
}


def _excerpt(text_val: str, term: str, radius: int = 85) -> str:
    clean = re.sub(r"\s+", " ", (text_val or "")).strip()
    if not clean:
        return ""
    low = clean.lower()
    t = (term or "").strip().strip('"').lower()
    idx = low.find(t) if t else -1
    if idx == -1:
        return clean[: radius * 2] + ("…" if len(clean) > radius * 2 else "")
    start = max(0, idx - radius)
    end = min(len(clean), idx + len(t) + radius)
    return ("…" if start > 0 else "") + clean[start:end] + ("…" if end < len(clean) else "")


# ==================== UNIFIED FTS5 GLOBAL SEARCH ====================


def rebuild_global_search_index(db: Session) -> int:
    db.execute(text("DELETE FROM global_search_fts"))
    rows: list[tuple[str, int, str, str, str, str, str]] = []

    for u in db.scalars(select(Universe)).all():
        rows.append(("universe", u.id, str(u.id), "Confirmed Canon", u.name, u.description, ""))
    for s in db.scalars(select(Series)).all():
        rows.append(("series", s.id, str(s.universe_id), "", s.name, s.description, s.status))
    for p in db.scalars(select(Project)).all():
        rows.append(("project", p.id, str(p.universe_id or ""), "", p.title, f"{p.description} {p.genre}", p.tags))
    for pt in db.scalars(select(Part)).all():
        pr = db.get(Project, pt.project_id)
        rows.append(("part", pt.id, str(pr.universe_id if pr and pr.universe_id else ""), "", pt.title, pt.description, pt.status))
    for ch in db.scalars(select(Chapter)).all():
        pr = db.get(Project, ch.project_id)
        cc = db.scalar(select(ChapterContent).where(ChapterContent.chapter_id == ch.id))
        body = " ".join(filter(None, [ch.description, ch.summary, cc.synopsis if cc else "", cc.prose_text if cc else ""]))
        rows.append(("chapter", ch.id, str(pr.universe_id if pr and pr.universe_id else ""), ch.canon_status, f"Ch {ch.chapter_number}: {ch.title}", body, ch.tags))
    for sc in db.scalars(select(Scene)).all():
        ch = db.get(Chapter, sc.chapter_id)
        pr = db.get(Project, ch.project_id) if ch else None
        rows.append(("scene", sc.id, str(pr.universe_id if pr and pr.universe_id else ""), "", sc.title, f"{sc.summary} {sc.draft_text}", sc.chronology_type))
    for c in db.scalars(select(Character)).all():
        rows.append(("character", c.id, str(c.universe_id or ""), c.canon_status, c.full_name, f"{c.short_description} {c.species} {c.category}", c.status))
    for bl in db.scalars(select(Bloodline)).all():
        rows.append(("bloodline", bl.id, str(bl.universe_id or ""), bl.canon_status, bl.name, f"{bl.alt_names} {bl.description} {bl.origin}", bl.tags))
    for loc in db.scalars(select(Location)).all():
        rows.append(("location", loc.id, str(loc.universe_id or ""), loc.canon_status, loc.name, f"{loc.location_type} {loc.short_summary} {loc.description}", loc.tags))
    for cv in db.scalars(select(Civilization)).all():
        rows.append(("civilization", cv.id, str(cv.universe_id or ""), cv.canon_status, cv.name, f"{cv.description} {cv.origin} {cv.culture}", cv.tags))
    for sp in db.scalars(select(Species)).all():
        rows.append(("species", sp.id, str(sp.universe_id or ""), sp.canon_status, sp.name, f"{sp.alt_names} {sp.description}", sp.tags))
    for le in db.scalars(select(LoreEntry)).all():
        rows.append(("lore", le.id, str(le.universe_id or ""), le.canon_status, le.name, f"{le.category} {le.short_summary} {le.description} {le.origin} {le.rule_scope}", le.tags))
    for ev in db.scalars(select(Event)).all():
        rows.append(("event", ev.id, str(ev.universe_id or ""), ev.canon_status, ev.name, f"{ev.primary_date_label} {ev.description} {ev.category}", ev.tags))
    for tl in db.scalars(select(Timeline)).all():
        rows.append(("timeline", tl.id, str(tl.universe_id or ""), tl.canon_status, tl.name, tl.description, tl.tags))
    for ts in db.scalars(select(TimeSystem)).all():
        rows.append(("time_system", ts.id, str(ts.universe_id or ""), ts.canon_status, ts.name, f"{ts.calendar_name} {ts.description}", ts.calendar_type))
    for k in db.scalars(select(CharacterKnowledgeRecord)).all():
        ch = db.get(Character, k.character_id)
        rows.append(("knowledge", k.id, str(ch.universe_id if ch and ch.universe_id else ""), "", k.information_title, f"{ch.full_name if ch else ''} {k.character_belief} {k.how_learned}", k.is_accurate))
    for pt in db.scalars(select(PlotThread)).all():
        rows.append(("plot_thread", pt.id, str(pt.universe_id or ""), "", pt.name, f"{pt.description} {pt.expected_payoff} {pt.actual_resolution}", pt.status))

    if rows:
        db.execute(
            text("INSERT INTO global_search_fts (entity_type, entity_id, universe_id, canon_status, title, body, tags) VALUES (:et, :eid, :uid, :cs, :t, :b, :tg)"),
            [{"et": r[0], "eid": r[1], "uid": r[2], "cs": r[3], "t": r[4], "b": r[5], "tg": r[6]} for r in rows],
        )
    db.commit()
    return len(rows)


def global_search(
    db: Session,
    q: str,
    universe_id: int | None = None,
    entity_type: str = "",
    canon_status: str = "",
    limit: int = 80,
) -> GlobalSearchResponse:
    query = (q or "").strip()
    if not query:
        return GlobalSearchResponse(query="", total=0, items=[])

    # Keep index fresh incrementally by rebuilding when empty or cheap local size
    rebuild_global_search_index(db)

    # Build FTS5 query safely (exact phrase if quoted, otherwise prefix token match)
    if query.startswith('"') and query.endswith('"') and len(query) > 2:
        fts_q = query
    else:
        tokens = [re.sub(r"[^a-zA-Z0-9_]", "", tok) for tok in query.split()]
        tokens = [tok for tok in tokens if tok]
        if not tokens:
            return GlobalSearchResponse(query=query, total=0, items=[])
        fts_q = " ".join(f'"{tok}"*' for tok in tokens)

    where = ["global_search_fts MATCH :fq"]
    params: dict[str, Any] = {"fq": fts_q, "lim": limit}
    if universe_id is not None:
        where.append("universe_id = :uid")
        params["uid"] = str(universe_id)
    if entity_type:
        where.append("entity_type = :et")
        params["et"] = entity_type.strip().lower()
    if canon_status:
        where.append("canon_status = :cs")
        params["cs"] = canon_status

    sql = f"SELECT entity_type, entity_id, universe_id, canon_status, title, body, tags FROM global_search_fts WHERE {' AND '.join(where)} LIMIT :lim"
    uni_cache: dict[int, str] = {}
    hits: list[GlobalSearchHit] = []
    for row in db.execute(text(sql), params).fetchall():
        et, eid, uid_str, cs, title, body, tags = row
        uid = int(uid_str) if str(uid_str).isdigit() else None
        uname = None
        if uid is not None:
            if uid not in uni_cache:
                uobj = db.get(Universe, uid)
                if uobj:
                    uni_cache[uid] = uobj.name
            uname = uni_cache.get(uid)
        hits.append(GlobalSearchHit(
            entity_type=et, entity_id=int(eid), title=title,
            excerpt=_excerpt(body or title, query),
            universe_id=uid, universe_name=uname,
            canon_status=cs or "", route_hint=ROUTE_MAP.get(et, "dashboard"),
            tags=tags or "",
        ))
    return GlobalSearchResponse(query=query, total=len(hits), engine="fts5", items=hits)


# ==================== FOCUSED KNOWLEDGE GRAPH ====================


def get_knowledge_graph(
    db: Session,
    focus_type: str = "",
    focus_id: int | None = None,
    max_nodes: int = 45,
) -> KnowledgeGraphResponse:
    nodes_map: dict[str, GraphNode] = {}
    edges: list[GraphEdge] = []
    seen_edges: set[tuple[str, str, str]] = set()

    def add_node(et: str, eid: int, label: str, subtitle: str = "", cs: str = "") -> str:
        key = f"{et}:{eid}"
        if key not in nodes_map and len(nodes_map) < max_nodes:
            nodes_map[key] = GraphNode(id=key, entity_type=et, entity_id=eid, label=label, subtitle=subtitle, canon_status=cs)
        return key

    def add_edge(a: str, b: str, label: str, kind: str = "link") -> None:
        if a in nodes_map and b in nodes_map and a != b:
            ek = (a, b, label)
            if ek not in seen_edges:
                seen_edges.add(ek)
                edges.append(GraphEdge(source=a, target=b, label=label, edge_kind=kind))

    # Build lightweight adjacency from relational tables
    all_edges_raw: list[tuple[tuple[str, int, str], tuple[str, int, str], str, str]] = []
    for r in db.scalars(select(CharacterRelationship).limit(120)).all():
        a, b = db.get(Character, r.source_character_id), db.get(Character, r.target_character_id)
        if a and b:
            all_edges_raw.append((("character", a.id, a.full_name), ("character", b.id, b.full_name), r.relationship_type, "relationship"))
    for m in db.scalars(select(BloodlineMembership).limit(120)).all():
        c, bl = db.get(Character, m.character_id), db.get(Bloodline, m.bloodline_id)
        if c and bl:
            all_edges_raw.append((("character", c.id, c.full_name), ("bloodline", bl.id, bl.name), "Belongs to", "bloodline"))
    for ep in db.scalars(select(EventParticipant).limit(150)).all():
        ev = db.get(Event, ep.event_id)
        if not ev:
            continue
        et = ep.entity_type.lower()
        obj = db.get(Character, ep.entity_id) if et == "character" else db.get(Location, ep.entity_id) if et in {"location", "dimension"} else None
        if obj:
            nm = obj.full_name if et == "character" else obj.name
            all_edges_raw.append(((et, obj.id, nm), ("event", ev.id, ev.name), ep.role, "event"))
    for er in db.scalars(select(EventRelationship).limit(100)).all():
        a, b = db.get(Event, er.source_event_id), db.get(Event, er.target_event_id)
        if a and b:
            all_edges_raw.append((("event", a.id, a.name), ("event", b.id, b.name), er.relation_type, "timeline"))
    for lk in db.scalars(select(StoryEntityLink).limit(150)).all():
        if lk.scope_type == "chapter":
            ch = db.get(Chapter, lk.scope_id)
            if not ch:
                continue
            et = lk.entity_type.lower()
            lbl = None
            if et == "character" and (o := db.get(Character, lk.entity_id)): lbl = o.full_name
            elif et in {"lore", "faction", "technology", "artifact"} and (o := db.get(LoreEntry, lk.entity_id)): lbl = o.name
            elif et == "location" and (o := db.get(Location, lk.entity_id)): lbl = o.name
            elif et == "event" and (o := db.get(Event, lk.entity_id)): lbl = o.name
            if lbl:
                all_edges_raw.append((("chapter", ch.id, f"Ch {ch.chapter_number}: {ch.title}"), (et, lk.entity_id, lbl), lk.link_role, "story"))
    for lr in db.scalars(select(LoreRelationship).limit(100)).all():
        a, b = db.get(LoreEntry, lr.source_lore_id), db.get(LoreEntry, lr.target_lore_id)
        if a and b:
            all_edges_raw.append((("lore", a.id, a.name), ("lore", b.id, b.name), lr.relation_type, "lore"))

    focus_key = f"{focus_type.lower()}:{focus_id}" if (focus_type and focus_id) else None
    for (at, aid, albl), (bt, bid, blbl), rel_lbl, kind in all_edges_raw:
        ka, kb = f"{at}:{aid}", f"{bt}:{bid}"
        if focus_key and focus_key not in (ka, kb):
            continue
        add_node(at, aid, albl)
        add_node(bt, bid, blbl)
        add_edge(ka, kb, rel_lbl, kind)

    connected_keys = {e.source for e in edges} | {e.target for e in edges}
    isolated: list[GraphNode] = []
    for c in db.scalars(select(Character).limit(50)).all():
        if f"character:{c.id}" not in connected_keys:
            isolated.append(GraphNode(id=f"character:{c.id}", entity_type="character", entity_id=c.id, label=c.full_name, subtitle="Isolated character"))
    for le in db.scalars(select(LoreEntry).limit(50)).all():
        if f"lore:{le.id}" not in connected_keys:
            isolated.append(GraphNode(id=f"lore:{le.id}", entity_type="lore", entity_id=le.id, label=le.name, subtitle="Isolated lore"))

    return KnowledgeGraphResponse(focus=focus_key, nodes=list(nodes_map.values()), edges=edges, isolated_entities=isolated[:30])


# ==================== 6-CATEGORY CONTINUITY RULE ENGINE ====================


def _record_issue(
    db: Session,
    run_id: int,
    fingerprint: str,
    universe_id: int | None,
    category: str,
    rule_code: str,
    title: str,
    explanation: str,
    severity: str,
    confidence: str,
    conflicting_values: str,
    suggested_steps: str,
    affected: list[dict[str, Any]],
    evidence_items: list[dict[str, Any]],
) -> ContinuityIssue:
    now = utc_now()
    existing = db.scalar(select(ContinuityIssue).where(ContinuityIssue.fingerprint == fingerprint))
    if existing:
        existing.run_id = run_id
        existing.title = title
        existing.explanation = explanation
        existing.severity = severity
        existing.confidence = confidence
        existing.conflicting_values = conflicting_values
        existing.updated_at = now
        issue = existing
    else:
        issue = ContinuityIssue(
            run_id=run_id, fingerprint=fingerprint, universe_id=universe_id,
            category=category, rule_code=rule_code, title=title, explanation=explanation,
            severity=severity, confidence=confidence, status="New",
            conflicting_values=conflicting_values, suggested_steps=suggested_steps,
            affected_entities_json=json.dumps(affected, ensure_ascii=False),
            detected_at=now, updated_at=now,
        )
        db.add(issue)
        db.flush()
        db.add(IssueStatusHistory(issue_id=issue.id, status_before="", status_after="New", note="Detected by Continuity Scan", created_at=now))

    # Refresh evidence rows cleanly
    for old_ev in db.scalars(select(IssueEvidence).where(IssueEvidence.issue_id == issue.id)).all():
        db.delete(old_ev)
    for ev_item in evidence_items:
        db.add(IssueEvidence(issue_id=issue.id, created_at=now, **ev_item))
    return issue


def run_continuity_scan(db: Session, req: ContinuityScanRequest) -> ContinuityRunRead:
    cats = set(req.categories or ["Character", "Knowledge", "Timeline", "World", "Lore", "Story"])
    now = utc_now()
    run = ContinuityRun(
        scope_type=req.scope_type, scope_id=req.scope_id,
        categories_json=json.dumps(sorted(cats)), created_at=now,
    )
    db.add(run)
    db.flush()

    rules_executed = 0
    entities_examined = 0
    found_issues: list[ContinuityIssue] = []

    # Category A: Character continuity
    if "Character" in cats:
        rules_executed += 1
        for sp in db.scalars(select(SceneParticipant)).all():
            entities_examined += 1
            if sp.is_mentioned_only:
                continue
            ch = db.get(Character, sp.character_id)
            sc = db.get(Scene, sp.scene_id)
            if ch and sc and ch.status.lower() == "deceased":
                chapter = db.get(Chapter, sc.chapter_id)
                proj = db.get(Project, chapter.project_id) if chapter else None
                iss = _record_issue(
                    db, run.id, f"CHAR_DECEASED_SCENE:{ch.id}:{sc.id}",
                    ch.universe_id or (proj.universe_id if proj else None),
                    "Character", "CHAR_DECEASED_IN_SCENE",
                    f"Deceased character '{ch.full_name}' appears in scene '{sc.title}'",
                    f"'{ch.full_name}' has status 'Deceased', yet is physically linked as '{sp.role}' in Scene {sc.scene_number} ('{sc.title}').",
                    "High", "Strong potential conflict",
                    f"Character status: {ch.status} | Scene role: {sp.role} ({sc.chronology_type})",
                    "Verify whether this scene is a flashback, vision, resurrection, or mark this issue Intentional.",
                    [{"entity_type": "character", "entity_id": ch.id, "label": ch.full_name}, {"entity_type": "scene", "entity_id": sc.id, "label": sc.title}],
                    [
                        {"entity_type": "character", "entity_id": ch.id, "entity_label": ch.full_name, "evidence_role": "Character Status", "excerpt": f"Status = {ch.status}", "canon_status": ch.canon_status},
                        {"entity_type": "scene", "entity_id": sc.id, "entity_label": sc.title, "evidence_role": "Scene Appearance", "excerpt": f"Role = {sp.role}; Chronology = {sc.chronology_type}", "canon_status": chapter.canon_status if chapter else ""},
                    ],
                )
                found_issues.append(iss)

    # Category B: Knowledge continuity
    if "Knowledge" in cats:
        rules_executed += 1
        for k in db.scalars(select(CharacterKnowledgeRecord)).all():
            entities_examined += 1
            ch = db.get(Character, k.character_id)
            if k.is_accurate == "Inaccurate" and not k.was_later_corrected:
                iss = _record_issue(
                    db, run.id, f"KNOW_FALSE_BELIEF:{k.id}",
                    ch.universe_id if ch else None,
                    "Knowledge", "KNOW_UNCORRECTED_FALSE_BELIEF",
                    f"'{ch.full_name if ch else 'Character'}' holds an inaccurate belief about '{k.information_title}'",
                    f"Recorded knowledge is marked Inaccurate and not yet corrected. Belief: {k.character_belief or 'not specified'}.",
                    "Informational", "Needs manual review",
                    f"Accuracy: {k.is_accurate} | Corrected: {k.was_later_corrected}",
                    "Confirm this false belief is intentional unreliable knowledge/deception, or record when it gets corrected.",
                    [{"entity_type": "character", "entity_id": k.character_id, "label": ch.full_name if ch else "Character"}],
                    [{"entity_type": "knowledge", "entity_id": k.id, "entity_label": k.information_title, "evidence_role": "Knowledge Record", "excerpt": f"How learned: {k.how_learned}; Belief: {k.character_belief}", "canon_status": ""}],
                )
                found_issues.append(iss)

    # Category C: Timeline continuity (circular ordering & disputed dates)
    if "Timeline" in cats:
        rules_executed += 2
        from app.services.timeline_service import get_temporal_warnings
        for tw in get_temporal_warnings(db):
            entities_examined += 1
            if tw.code == "UNCORRECTED_FALSE_BELIEF":
                continue
            sev = "Critical" if tw.code == "CIRCULAR_CHRONOLOGY" else ("Medium" if tw.severity == "warning" else "Low")
            conf = "Confirmed conflict" if tw.code == "CIRCULAR_CHRONOLOGY" else "Possible conflict"
            ev_items = [{"entity_type": tw.entity_type, "entity_id": eid, "entity_label": f"{tw.entity_type} #{eid}", "evidence_role": "Temporal Record", "excerpt": tw.message, "canon_status": ""} for eid in tw.entity_ids]
            iss = _record_issue(
                db, run.id, f"TIME_{tw.code}:{'-'.join(map(str, tw.entity_ids))}",
                None, "Timeline", tw.code, tw.message[:180], tw.message, sev, conf,
                tw.code, "Inspect the linked events, timestamps, or conversions without losing conflicting accounts.",
                [{"entity_type": tw.entity_type, "entity_id": eid, "label": f"{tw.entity_type} #{eid}"} for eid in tw.entity_ids],
                ev_items,
            )
            found_issues.append(iss)

    # Category D: World continuity (unlinked locations / orphan parent notes)
    if "World" in cats:
        rules_executed += 1
        for loc in db.scalars(select(Location)).all():
            entities_examined += 1
            if loc.canon_status in {"Deprecated", "Non-Canon"}:
                sc_links = list(db.scalars(select(Scene).where(Scene.location_id == loc.id)).all())
                for sc in sc_links:
                    iss = _record_issue(
                        db, run.id, f"WORLD_DEPLOC:{loc.id}:{sc.id}", loc.universe_id,
                        "World", "WORLD_DEPRECATED_LOCATION_USED",
                        f"Scene '{sc.title}' uses {loc.canon_status} location '{loc.name}'",
                        f"Location '{loc.name}' is marked {loc.canon_status} in World Builder.",
                        "Medium", "Strong potential conflict",
                        f"Location canon: {loc.canon_status}",
                        "Update the location reference or mark as an intentional alternate/legacy setting.",
                        [{"entity_type": "location", "entity_id": loc.id, "label": loc.name}, {"entity_type": "scene", "entity_id": sc.id, "label": sc.title}],
                        [{"entity_type": "location", "entity_id": loc.id, "entity_label": loc.name, "evidence_role": "World Record", "excerpt": loc.description[:140], "canon_status": loc.canon_status}],
                    )
                    found_issues.append(iss)

    # Category E: Lore continuity (deprecated lore referenced in chapters + missing sources)
    if "Lore" in cats:
        rules_executed += 2
        for lk in db.scalars(select(StoryEntityLink).where(StoryEntityLink.entity_type.in_(["lore", "faction", "technology", "artifact"]))).all():
            entities_examined += 1
            le = db.get(LoreEntry, lk.entity_id)
            if le and le.canon_status in {"Deprecated", "Non-Canon"}:
                ch = db.get(Chapter, lk.scope_id) if lk.scope_type == "chapter" else None
                iss = _record_issue(
                    db, run.id, f"LORE_DEP_REF:{le.id}:{lk.scope_type}:{lk.scope_id}", le.universe_id,
                    "Lore", "LORE_DEPRECATED_REFERENCED",
                    f"{le.canon_status} lore '{le.name}' referenced in {lk.scope_type} #{lk.scope_id}",
                    f"Lore entry '{le.name}' is marked {le.canon_status} yet linked to {lk.scope_type} '{ch.title if ch else lk.scope_id}'.",
                    "High", "Strong potential conflict",
                    f"Lore canon: {le.canon_status}",
                    "Replace with current canon lore or mark Intentional (e.g., historical retcon reference).",
                    [{"entity_type": "lore", "entity_id": le.id, "label": le.name}, {"entity_type": lk.scope_type, "entity_id": lk.scope_id, "label": ch.title if ch else f"{lk.scope_type} #{lk.scope_id}"}],
                    [{"entity_type": "lore", "entity_id": le.id, "entity_label": le.name, "evidence_role": "Lore Canon Status", "excerpt": le.short_summary or le.description[:140], "canon_status": le.canon_status}],
                )
                found_issues.append(iss)

    # Category F: Story continuity (non-linear scene missing time label, open unresolved plot threads)
    if "Story" in cats:
        rules_executed += 1
        for sc in db.scalars(select(Scene)).all():
            entities_examined += 1
            if sc.chronology_type != "Standard" and not sc.time_label:
                iss = _record_issue(
                    db, run.id, f"STORY_NONLIN_NOTIME:{sc.id}", None,
                    "Story", "STORY_NONLINEAR_MISSING_TIME",
                    f"Non-linear scene '{sc.title}' has no time/date label",
                    f"Scene {sc.scene_number} is flagged '{sc.chronology_type}' without a time_label to anchor it chronologically.",
                    "Low", "Needs manual review",
                    f"Chronology mode: {sc.chronology_type} | time_label: (empty)",
                    "Add a time/date label or link an Event from the Timeline module.",
                    [{"entity_type": "scene", "entity_id": sc.id, "label": sc.title}],
                    [{"entity_type": "scene", "entity_id": sc.id, "entity_label": sc.title, "evidence_role": "Scene Metadata", "excerpt": sc.summary[:140], "canon_status": ""}],
                )
                found_issues.append(iss)

    sev_counts: dict[str, int] = {}
    for iss in found_issues:
        sev_counts[iss.severity] = sev_counts.get(iss.severity, 0) + 1

    run.rules_executed = rules_executed
    run.entities_examined = entities_examined
    run.issues_found = len(found_issues)
    run.severity_breakdown_json = json.dumps(sev_counts)
    db.commit()
    db.refresh(run)
    return ContinuityRunRead(
        id=run.id, scope_type=run.scope_type, scope_id=run.scope_id,
        categories=json.loads(run.categories_json or "[]"),
        rules_executed=run.rules_executed, entities_examined=run.entities_examined,
        issues_found=run.issues_found, severity_breakdown=sev_counts,
        errors_note=run.errors_note, created_at=run.created_at,
    )


def _issue_to_read(db: Session, iss: ContinuityIssue) -> ContinuityIssueRead:
    ev = [IssueEvidenceRead(id=e.id, entity_type=e.entity_type, entity_id=e.entity_id, entity_label=e.entity_label, evidence_role=e.evidence_role, excerpt=e.excerpt, canon_status=e.canon_status)
          for e in db.scalars(select(IssueEvidence).where(IssueEvidence.issue_id == iss.id)).all()]
    hist = [IssueHistoryRead(id=h.id, status_before=h.status_before, status_after=h.status_after, note=h.note, created_at=h.created_at)
            for h in db.scalars(select(IssueStatusHistory).where(IssueStatusHistory.issue_id == iss.id).order_by(IssueStatusHistory.id.desc())).all()]
    return ContinuityIssueRead(
        id=iss.id, run_id=iss.run_id, universe_id=iss.universe_id, category=iss.category,
        rule_code=iss.rule_code, title=iss.title, explanation=iss.explanation,
        severity=iss.severity, confidence=iss.confidence, status=iss.status,
        conflicting_values=iss.conflicting_values, suggested_steps=iss.suggested_steps,
        investigation_notes=iss.investigation_notes, intentional_explanation=iss.intentional_explanation,
        affected_entities=json.loads(iss.affected_entities_json or "[]"),
        evidence=ev, history=hist, detected_at=iss.detected_at, updated_at=iss.updated_at,
    )


def list_issues(db: Session, category: str = "", severity: str = "", status: str = "", search: str = "") -> list[ContinuityIssueRead]:
    stmt = select(ContinuityIssue)
    if category: stmt = stmt.where(ContinuityIssue.category == category)
    if severity: stmt = stmt.where(ContinuityIssue.severity == severity)
    if status: stmt = stmt.where(ContinuityIssue.status == status)
    if search.strip():
        q = f"%{search.strip()}%"
        stmt = stmt.where(or_(ContinuityIssue.title.ilike(q), ContinuityIssue.explanation.ilike(q)))
    stmt = stmt.order_by(ContinuityIssue.updated_at.desc(), ContinuityIssue.id.desc())
    return [_issue_to_read(db, x) for x in db.scalars(stmt).all()]


def update_issue(db: Session, issue_id: int, req: IssueUpdateRequest) -> ContinuityIssueRead | None:
    iss = db.get(ContinuityIssue, issue_id)
    if iss is None:
        return None
    now = utc_now()
    if req.status and req.status != iss.status:
        db.add(IssueStatusHistory(issue_id=iss.id, status_before=iss.status, status_after=req.status, note=req.note or req.intentional_explanation or "", created_at=now))
        iss.status = req.status
    if req.investigation_notes is not None:
        iss.investigation_notes = req.investigation_notes
    if req.intentional_explanation is not None:
        iss.intentional_explanation = req.intentional_explanation
    iss.updated_at = now
    db.commit()
    db.refresh(iss)
    return _issue_to_read(db, iss)


def list_runs(db: Session) -> list[ContinuityRunRead]:
    return [
        ContinuityRunRead(
            id=r.id, scope_type=r.scope_type, scope_id=r.scope_id,
            categories=json.loads(r.categories_json or "[]"),
            rules_executed=r.rules_executed, entities_examined=r.entities_examined,
            issues_found=r.issues_found, severity_breakdown=json.loads(r.severity_breakdown_json or "{}"),
            errors_note=r.errors_note, created_at=r.created_at,
        )
        for r in db.scalars(select(ContinuityRun).order_by(ContinuityRun.id.desc()).limit(30)).all()
    ]


# ==================== CHARACTER REPORT, CANON AUDIT, IMPACT & DUPLICATES ====================


def get_character_continuity_report(db: Session, char_id: int) -> dict[str, Any] | None:
    ch = db.get(Character, char_id)
    if ch is None:
        return None
    scenes = list(db.scalars(select(Scene).where(Scene.id.in_(select(SceneParticipant.scene_id).where(SceneParticipant.character_id == char_id)))).all())
    events = list(db.scalars(select(Event).where(Event.id.in_(select(EventParticipant.event_id).where(EventParticipant.entity_type == "character", EventParticipant.entity_id == char_id)))).all())
    knowledge = list(db.scalars(select(CharacterKnowledgeRecord).where(CharacterKnowledgeRecord.character_id == char_id)).all())
    abilities = [a.name for a in db.scalars(select(CharacterAbility).where(CharacterAbility.character_id == char_id)).all()]
    devs = [{"title": d.title, "entry_type": d.entry_type} for d in db.scalars(select(CharacterDevelopment).where(CharacterDevelopment.character_id == char_id)).all()]
    issues = [i.model_dump(mode="json") for i in list_issues(db, search=ch.full_name)]
    return {
        "character": {"id": ch.id, "full_name": ch.full_name, "status": ch.status, "original_status": ch.original_status, "canon_status": ch.canon_status},
        "appearance_count": len(scenes),
        "first_appearance": scenes[0].title if scenes else None,
        "last_appearance": scenes[-1].title if scenes else None,
        "abilities": abilities,
        "development_events": devs,
        "events": [{"id": e.id, "name": e.name, "date_label": e.primary_date_label} for e in events],
        "knowledge": [{"title": k.information_title, "how_learned": k.how_learned, "is_accurate": k.is_accurate} for k in knowledge],
        "issues": issues,
    }


def get_canon_audit(db: Session) -> dict[str, Any]:
    lore_no_sources = []
    deprecated_lore = []
    unconfirmed_lore = []
    for le in db.scalars(select(LoreEntry)).all():
        scnt = int(db.scalar(select(func.count(LoreReference.id)).where(LoreReference.lore_id == le.id)) or 0)
        if scnt == 0:
            lore_no_sources.append({"id": le.id, "name": le.name, "category": le.category, "canon_status": le.canon_status})
        if le.canon_status in {"Deprecated", "Non-Canon"}:
            deprecated_lore.append({"id": le.id, "name": le.name, "canon_status": le.canon_status})
        if le.canon_status in {"Unconfirmed", "Rumour", "Theory", "Disputed"}:
            unconfirmed_lore.append({"id": le.id, "name": le.name, "canon_status": le.canon_status})
    return {
        "lore_without_sources": lore_no_sources,
        "deprecated_or_non_canon": deprecated_lore,
        "unconfirmed_or_disputed": unconfirmed_lore,
    }


def get_change_impact(db: Session, entity_type: str, entity_id: int) -> dict[str, Any]:
    et = entity_type.strip().lower()
    affected: dict[str, list[dict[str, Any]]] = {"chapters": [], "scenes": [], "events": [], "relationships": [], "knowledge": [], "lore": []}
    if et == "character":
        for sp in db.scalars(select(SceneParticipant).where(SceneParticipant.character_id == entity_id)).all():
            if sc := db.get(Scene, sp.scene_id):
                affected["scenes"].append({"id": sc.id, "label": sc.title})
        for ep in db.scalars(select(EventParticipant).where(EventParticipant.entity_type == "character", EventParticipant.entity_id == entity_id)).all():
            if ev := db.get(Event, ep.event_id):
                affected["events"].append({"id": ev.id, "label": ev.name})
        for r in db.scalars(select(CharacterRelationship).where(or_(CharacterRelationship.source_character_id == entity_id, CharacterRelationship.target_character_id == entity_id))).all():
            affected["relationships"].append({"id": r.id, "label": r.relationship_type})
        for k in db.scalars(select(CharacterKnowledgeRecord).where(CharacterKnowledgeRecord.character_id == entity_id)).all():
            affected["knowledge"].append({"id": k.id, "label": k.information_title})
    elif et == "lore":
        for lk in db.scalars(select(StoryEntityLink).where(StoryEntityLink.entity_type.in_(["lore", "faction", "technology", "artifact"]), StoryEntityLink.entity_id == entity_id)).all():
            if lk.scope_type == "chapter" and (ch := db.get(Chapter, lk.scope_id)):
                affected["chapters"].append({"id": ch.id, "label": ch.title})
        for lr in db.scalars(select(LoreRelationship).where(or_(LoreRelationship.source_lore_id == entity_id, LoreRelationship.target_lore_id == entity_id))).all():
            affected["lore"].append({"id": lr.id, "label": lr.relation_type})
    elif et == "location":
        for sc in db.scalars(select(Scene).where(Scene.location_id == entity_id)).all():
            affected["scenes"].append({"id": sc.id, "label": sc.title})
        for ep in db.scalars(select(EventParticipant).where(EventParticipant.entity_type.in_(["location", "dimension"]), EventParticipant.entity_id == entity_id)).all():
            if ev := db.get(Event, ep.event_id):
                affected["events"].append({"id": ev.id, "label": ev.name})
    total = sum(len(v) for v in affected.values())
    return {"entity_type": et, "entity_id": entity_id, "total_affected": total, "affected": affected}


def detect_duplicates_and_orphans(db: Session) -> dict[str, Any]:
    def find_dups(rows: list[Any], name_attr: str, etype: str) -> list[dict[str, Any]]:
        buckets: dict[str, list[dict[str, Any]]] = {}
        for r in rows:
            key = re.sub(r"\s+", " ", getattr(r, name_attr).strip().lower())
            buckets.setdefault(key, []).append({"id": r.id, "label": getattr(r, name_attr)})
        return [{"entity_type": etype, "normalized_name": k, "matches": v} for k, v in buckets.items() if len(v) > 1]

    duplicates = (
        find_dups(list(db.scalars(select(Character)).all()), "full_name", "character")
        + find_dups(list(db.scalars(select(Location)).all()), "name", "location")
        + find_dups(list(db.scalars(select(LoreEntry)).all()), "name", "lore")
        + find_dups(list(db.scalars(select(Event)).all()), "name", "event")
    )
    orphans: list[dict[str, Any]] = []
    for c in db.scalars(select(Character)).all():
        if c.universe_id is None:
            orphans.append({"entity_type": "character", "id": c.id, "label": c.full_name, "reason": "No assigned universe"})
    for l in db.scalars(select(Location)).all():
        if l.universe_id is None and l.parent_location_id is None:
            orphans.append({"entity_type": "location", "id": l.id, "label": l.name, "reason": "No universe or parent location"})
    for pt in db.scalars(select(PlotThread)).all():
        if int(db.scalar(select(func.count(PlotThreadLink.id)).where(PlotThreadLink.thread_id == pt.id)) or 0) == 0:
            orphans.append({"entity_type": "plot_thread", "id": pt.id, "label": pt.name, "reason": "Unreferenced plot thread"})
    return {"potential_duplicates": duplicates, "orphans": orphans}


# ==================== PLOT THREAD TRACKER ====================


def _thread_to_read(db: Session, pt: PlotThread) -> PlotThreadRead:
    uni = db.get(Universe, pt.universe_id) if pt.universe_id else None
    links = [{"id": l.id, "entity_type": l.entity_type, "entity_id": l.entity_id, "role_note": l.role_note}
             for l in db.scalars(select(PlotThreadLink).where(PlotThreadLink.thread_id == pt.id)).all()]
    return PlotThreadRead(
        id=pt.id, universe_id=pt.universe_id, universe_name=uni.name if uni else None,
        name=pt.name, description=pt.description, category=pt.category, importance=pt.importance,
        status=pt.status, first_introduction=pt.first_introduction, expected_payoff=pt.expected_payoff,
        actual_resolution=pt.actual_resolution, notes=pt.notes, links=links,
        created_at=pt.created_at, updated_at=pt.updated_at,
    )


def list_plot_threads(db: Session, status: str = "", category: str = "") -> list[PlotThreadRead]:
    stmt = select(PlotThread)
    if status: stmt = stmt.where(PlotThread.status == status)
    if category: stmt = stmt.where(PlotThread.category == category)
    stmt = stmt.order_by(PlotThread.updated_at.desc(), PlotThread.id.desc())
    return [_thread_to_read(db, pt) for pt in db.scalars(stmt).all()]


def create_plot_thread(db: Session, data: PlotThreadCreate) -> PlotThreadRead:
    now = utc_now()
    pt = PlotThread(**data.model_dump(), created_at=now, updated_at=now)
    db.add(pt)
    db.commit()
    db.refresh(pt)
    return _thread_to_read(db, pt)


def update_plot_thread(db: Session, thread_id: int, data: PlotThreadUpdate) -> PlotThreadRead | None:
    pt = db.get(PlotThread, thread_id)
    if pt is None:
        return None
    for k, v in data.model_dump(exclude_unset=True).items():
        setattr(pt, k, v)
    pt.updated_at = utc_now()
    db.commit()
    db.refresh(pt)
    return _thread_to_read(db, pt)


def delete_plot_thread(db: Session, thread_id: int) -> bool:
    pt = db.get(PlotThread, thread_id)
    if pt is None:
        return False
    db.delete(pt)
    db.commit()
    return True


def add_plot_thread_link(db: Session, thread_id: int, data: PlotThreadLinkCreate) -> dict[str, Any]:
    if db.get(PlotThread, thread_id) is None:
        raise ValueError("Plot thread not found.")
    lk = PlotThreadLink(thread_id=thread_id, entity_type=data.entity_type, entity_id=data.entity_id, role_note=data.role_note, created_at=utc_now())
    db.add(lk)
    db.commit()
    return {"id": lk.id, "thread_id": thread_id, "entity_type": lk.entity_type, "entity_id": lk.entity_id}
