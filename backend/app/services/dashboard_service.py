"""Service layer for Dashboard real-time metrics, recent activity, and recently accessed content."""

from __future__ import annotations

from datetime import timedelta

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.ai import AIProposal
from app.models.character import Character
from app.models.continuity import ContinuityIssue, PlotThread
from app.models.lore import LoreEntry
from app.models.part import Part
from app.models.project import Project
from app.models.relationship import Bloodline, BloodlineBranch, BloodlineMembership, CharacterRelationship
from app.models.series import Series
from app.models.story import Chapter, Scene
from app.models.timeline import CharacterKnowledgeRecord, Event, Timeline, TimeSystem
from app.models.universe import Universe
from app.models.world import Civilization, Location, Species
from app.schemas.dashboard import (
    ActivityItem,
    BloodlineSummaryMini,
    CharacterSummaryMini,
    DashboardResponse,
    DashboardStats,
    LocationSummaryMini,
    LoreSummaryMini,
)
from app.services.project_service import list_projects
from app.services.settings_service import measure_storage
from app.services.universe_service import list_universes
from app.utils.time_utils import utc_now

RECENT_WINDOW_DAYS = 7


def _collect_recent_activity(db: Session, limit: int = 8) -> list[ActivityItem]:
    items: list[ActivityItem] = []

    for u in db.scalars(select(Universe).order_by(Universe.updated_at.desc()).limit(limit)).all():
        items.append(
            ActivityItem(
                entity_type="universe",
                display_type="Universe",
                id=u.id,
                title=u.name,
                subtitle="Fictional universe",
                universe_id=u.id,
                timestamp=u.updated_at,
            )
        )

    for s in db.scalars(
        select(Series)
        .options(joinedload(Series.universe))
        .order_by(Series.updated_at.desc())
        .limit(limit)
    ).all():
        items.append(
            ActivityItem(
                entity_type="series",
                display_type="Series",
                id=s.id,
                title=s.name,
                subtitle=f"In {s.universe.name}" if s.universe else "Series",
                status=s.status,
                universe_id=s.universe_id,
                series_id=s.id,
                timestamp=s.updated_at,
            )
        )

    for p in db.scalars(
        select(Project)
        .options(joinedload(Project.universe), joinedload(Project.series))
        .order_by(Project.updated_at.desc())
        .limit(limit)
    ).all():
        is_book = p.series_id is not None
        if is_book and p.series:
            sub = f"{p.series.name} · {p.universe.name}" if p.universe else p.series.name
        elif p.universe:
            sub = f"In {p.universe.name}"
        else:
            sub = "Unassigned project"
        items.append(
            ActivityItem(
                entity_type="book" if is_book else "project",
                display_type="Book" if is_book else p.project_type,
                id=p.id,
                title=p.title,
                subtitle=sub,
                status=p.status,
                universe_id=p.universe_id,
                series_id=p.series_id,
                project_id=p.id,
                timestamp=p.updated_at,
            )
        )

    for pt in db.scalars(
        select(Part)
        .options(joinedload(Part.project))
        .order_by(Part.updated_at.desc())
        .limit(limit)
    ).all():
        proj = pt.project
        items.append(
            ActivityItem(
                entity_type="part",
                display_type=f"Part {pt.part_number}",
                id=pt.id,
                title=pt.title,
                subtitle=f"In {proj.title}" if proj else "Part",
                status=pt.status,
                universe_id=proj.universe_id if proj else None,
                series_id=proj.series_id if proj else None,
                project_id=pt.project_id,
                timestamp=pt.updated_at,
            )
        )

    items.sort(key=lambda item: item.timestamp, reverse=True)
    return items[:limit]


def _collect_recently_accessed(db: Session, limit: int = 6) -> list[ActivityItem]:
    items: list[ActivityItem] = []

    for u in db.scalars(
        select(Universe)
        .where(Universe.last_accessed_at.is_not(None))
        .order_by(Universe.last_accessed_at.desc())
        .limit(limit)
    ).all():
        items.append(
            ActivityItem(
                entity_type="universe",
                display_type="Universe",
                id=u.id,
                title=u.name,
                subtitle="Universe",
                universe_id=u.id,
                timestamp=u.last_accessed_at,  # type: ignore[arg-type]
            )
        )

    for s in db.scalars(
        select(Series)
        .options(joinedload(Series.universe))
        .where(Series.last_accessed_at.is_not(None))
        .order_by(Series.last_accessed_at.desc())
        .limit(limit)
    ).all():
        items.append(
            ActivityItem(
                entity_type="series",
                display_type="Series",
                id=s.id,
                title=s.name,
                subtitle=f"In {s.universe.name}" if s.universe else "Series",
                status=s.status,
                universe_id=s.universe_id,
                series_id=s.id,
                timestamp=s.last_accessed_at,  # type: ignore[arg-type]
            )
        )

    for p in db.scalars(
        select(Project)
        .options(joinedload(Project.universe), joinedload(Project.series))
        .where(Project.last_accessed_at.is_not(None))
        .order_by(Project.last_accessed_at.desc())
        .limit(limit)
    ).all():
        is_book = p.series_id is not None
        sub = (
            f"{p.series.name} · {p.universe.name}"
            if (is_book and p.series and p.universe)
            else p.series.name
            if (is_book and p.series)
            else f"In {p.universe.name}"
            if p.universe
            else "Unassigned project"
        )
        items.append(
            ActivityItem(
                entity_type="book" if is_book else "project",
                display_type="Book" if is_book else p.project_type,
                id=p.id,
                title=p.title,
                subtitle=sub,
                status=p.status,
                universe_id=p.universe_id,
                series_id=p.series_id,
                project_id=p.id,
                timestamp=p.last_accessed_at,  # type: ignore[arg-type]
            )
        )

    items.sort(key=lambda item: item.timestamp, reverse=True)
    return items[:limit]


def get_dashboard_data(db: Session) -> DashboardResponse:
    total_universes = int(db.scalar(select(func.count(Universe.id))) or 0)
    total_series = int(db.scalar(select(func.count(Series.id))) or 0)
    total_projects = int(db.scalar(select(func.count(Project.id))) or 0)
    total_books = int(
        db.scalar(select(func.count(Project.id)).where(Project.series_id.is_not(None))) or 0
    )
    total_standalone = total_projects - total_books
    total_parts = int(db.scalar(select(func.count(Part.id))) or 0)
    total_characters = int(db.scalar(select(func.count(Character.id))) or 0)
    total_locations = int(db.scalar(select(func.count(Location.id))) or 0)
    total_planets = int(
        db.scalar(select(func.count(Location.id)).where(func.lower(Location.location_type) == "planet")) or 0
    )
    total_dimensions = int(
        db.scalar(select(func.count(Location.id)).where(func.lower(Location.location_type) == "dimension")) or 0
    )
    total_civilizations = int(db.scalar(select(func.count(Civilization.id))) or 0)
    total_species = int(db.scalar(select(func.count(Species.id))) or 0)
    total_lore = int(db.scalar(select(func.count(LoreEntry.id))) or 0)
    power_systems = int(db.scalar(select(func.count(LoreEntry.id)).where(func.lower(LoreEntry.category) == "power system")) or 0)
    technologies = int(db.scalar(select(func.count(LoreEntry.id)).where(func.lower(LoreEntry.category) == "technology")) or 0)
    artifacts = int(db.scalar(select(func.count(LoreEntry.id)).where(func.lower(LoreEntry.category) == "artifact")) or 0)
    factions = int(db.scalar(select(func.count(LoreEntry.id)).where(func.lower(LoreEntry.category) == "faction")) or 0)
    universal_laws = int(db.scalar(select(func.count(LoreEntry.id)).where(func.lower(LoreEntry.category) == "universal law")) or 0)
    confirmed_canon = int(db.scalar(select(func.count(LoreEntry.id)).where(LoreEntry.canon_status == "Confirmed Canon")) or 0)
    provisional_canon = int(db.scalar(select(func.count(LoreEntry.id)).where(LoreEntry.canon_status == "Provisional Canon")) or 0)
    total_relationships = int(db.scalar(select(func.count(CharacterRelationship.id))) or 0)
    total_family_connections = int(
        db.scalar(select(func.count(CharacterRelationship.id)).where(func.lower(CharacterRelationship.category) == "family")) or 0
    )
    total_bloodlines = int(db.scalar(select(func.count(Bloodline.id))) or 0)
    total_bloodline_branches = int(db.scalar(select(func.count(BloodlineBranch.id))) or 0)
    active_bloodlines = int(
        db.scalar(select(func.count(Bloodline.id)).where(func.lower(Bloodline.status) == "active")) or 0
    )
    extinct_bloodlines = int(
        db.scalar(select(func.count(Bloodline.id)).where(func.lower(Bloodline.status) == "extinct")) or 0
    )
    resurrected_bloodlines = int(
        db.scalar(select(func.count(Bloodline.id)).where(func.lower(Bloodline.status) == "resurrected")) or 0
    )
    total_time_systems = int(db.scalar(select(func.count(TimeSystem.id))) or 0)
    total_timelines = int(db.scalar(select(func.count(Timeline.id))) or 0)
    total_events = int(db.scalar(select(func.count(Event.id))) or 0)
    disputed_events = int(db.scalar(select(func.count(Event.id)).where(Event.date_precision == "Disputed")) or 0)
    total_knowledge_records = int(db.scalar(select(func.count(CharacterKnowledgeRecord.id))) or 0)
    from app.services.timeline_service import get_temporal_warnings
    temporal_warnings_count = len(get_temporal_warnings(db))
    total_chapters = int(db.scalar(select(func.count(Chapter.id))) or 0)
    total_scenes = int(db.scalar(select(func.count(Scene.id))) or 0)
    total_word_count = int(db.scalar(select(func.coalesce(func.sum(Chapter.word_count), 0))) or 0)
    open_continuity_issues = int(
        db.scalar(select(func.count(ContinuityIssue.id)).where(ContinuityIssue.status.in_(["New", "Under Review", "Confirmed", "Needs More Information"]))) or 0
    )
    total_plot_threads = int(db.scalar(select(func.count(PlotThread.id))) or 0)
    pending_ai_proposals = int(db.scalar(select(func.count(AIProposal.id)).where(AIProposal.status == "pending")) or 0)
    recent_lineages = []
    for bl in db.scalars(select(Bloodline).order_by(Bloodline.updated_at.desc(), Bloodline.id.desc()).limit(6)).all():
        uni = db.get(Universe, bl.universe_id) if bl.universe_id else None
        b_cnt = int(db.scalar(select(func.count(BloodlineBranch.id)).where(BloodlineBranch.bloodline_id == bl.id)) or 0)
        m_cnt = int(db.scalar(select(func.count(BloodlineMembership.id)).where(BloodlineMembership.bloodline_id == bl.id)) or 0)
        recent_lineages.append(
            BloodlineSummaryMini(
                id=bl.id, name=bl.name, status=bl.status,
                universe_name=uni.name if uni else None,
                branch_count=b_cnt, member_count=m_cnt, updated_at=bl.updated_at,
            )
        )
    recent_lore = [
        LoreSummaryMini(
            id=le.id, name=le.name, category=le.category, canon_status=le.canon_status,
            universe_name=le.universe.name if le.universe else None, updated_at=le.updated_at,
        )
        for le in db.scalars(
            select(LoreEntry).options(joinedload(LoreEntry.universe)).order_by(LoreEntry.updated_at.desc(), LoreEntry.id.desc()).limit(6)
        ).all()
    ]
    recent_locations = [
        LocationSummaryMini(
            id=loc.id,
            name=loc.name,
            location_type=loc.location_type,
            universe_name=loc.universe.name if loc.universe else None,
            updated_at=loc.updated_at,
        )
        for loc in db.scalars(
            select(Location)
            .options(joinedload(Location.universe))
            .order_by(Location.updated_at.desc(), Location.id.desc())
            .limit(6)
        ).all()
    ]
    chars_by_category = {
        str(cat): int(cnt)
        for cat, cnt in db.execute(
            select(Character.category, func.count(Character.id)).group_by(Character.category)
        ).all()
    }
    chars_by_status = {
        str(st): int(cnt)
        for st, cnt in db.execute(
            select(Character.status, func.count(Character.id)).group_by(Character.status)
        ).all()
    }
    recent_chars_created = [
        CharacterSummaryMini(
            id=c.id,
            full_name=c.full_name,
            category=c.category,
            status=c.status,
            universe_name=c.universe.name if c.universe else None,
            profile_image_path=c.profile_image_path,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in db.scalars(
            select(Character)
            .options(joinedload(Character.universe))
            .order_by(Character.created_at.desc(), Character.id.desc())
            .limit(5)
        ).all()
    ]
    recent_chars_updated = [
        CharacterSummaryMini(
            id=c.id,
            full_name=c.full_name,
            category=c.category,
            status=c.status,
            universe_name=c.universe.name if c.universe else None,
            profile_image_path=c.profile_image_path,
            created_at=c.created_at,
            updated_at=c.updated_at,
        )
        for c in db.scalars(
            select(Character)
            .options(joinedload(Character.universe))
            .order_by(Character.updated_at.desc(), Character.id.desc())
            .limit(5)
        ).all()
    ]
    unassigned_projects = int(
        db.scalar(select(func.count(Project.id)).where(Project.universe_id.is_(None))) or 0
    )

    cutoff = utc_now() - timedelta(days=RECENT_WINDOW_DAYS)
    recently_updated_count = int(
        db.scalar(select(func.count(Project.id)).where(Project.updated_at >= cutoff)) or 0
    )

    recent_projects = list_projects(db, sort="updated_desc", limit=6)
    recent_universes = list_universes(db, sort="updated_desc", limit=4)
    recent_activity = _collect_recent_activity(db, limit=8)
    recently_accessed = _collect_recently_accessed(db, limit=6)
    storage = measure_storage()

    stats = DashboardStats(
        total_universes=total_universes,
        total_series=total_series,
        total_projects=total_projects,
        total_books=total_books,
        total_standalone_projects=total_standalone,
        total_parts=total_parts,
        total_characters=total_characters,
        total_locations=total_locations,
        total_planets=total_planets,
        total_dimensions=total_dimensions,
        total_civilizations=total_civilizations,
        total_species=total_species,
        total_lore=total_lore,
        power_systems=power_systems,
        technologies=technologies,
        artifacts=artifacts,
        factions=factions,
        universal_laws=universal_laws,
        confirmed_canon=confirmed_canon,
        provisional_canon=provisional_canon,
        total_relationships=total_relationships,
        total_family_connections=total_family_connections,
        total_bloodlines=total_bloodlines,
        total_bloodline_branches=total_bloodline_branches,
        active_bloodlines=active_bloodlines,
        extinct_bloodlines=extinct_bloodlines,
        resurrected_bloodlines=resurrected_bloodlines,
        total_time_systems=total_time_systems,
        total_timelines=total_timelines,
        total_events=total_events,
        disputed_events=disputed_events,
        total_knowledge_records=total_knowledge_records,
        temporal_warnings_count=temporal_warnings_count,
        total_chapters=total_chapters,
        total_scenes=total_scenes,
        total_word_count=total_word_count,
        open_continuity_issues=open_continuity_issues,
        total_plot_threads=total_plot_threads,
        pending_ai_proposals=pending_ai_proposals,
        characters_by_category=chars_by_category,
        characters_by_status=chars_by_status,
        unassigned_projects=unassigned_projects,
        recently_updated_count=recently_updated_count,
        recently_updated_window_days=RECENT_WINDOW_DAYS,
        storage=storage,
    )

    return DashboardResponse(
        stats=stats,
        recent_projects=recent_projects,
        recent_universes=recent_universes,
        recent_activity=recent_activity,
        recently_accessed=recently_accessed,
        recent_characters_created=recent_chars_created,
        recent_characters_updated=recent_chars_updated,
        recent_locations=recent_locations,
        recent_lore=recent_lore,
        recent_lineages=recent_lineages,
    )
