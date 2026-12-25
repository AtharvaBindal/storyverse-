"""Cross-hierarchy unified search across Universes, Series, Books, Standalone Projects, and Parts."""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.part import Part
from app.models.project import Project
from app.models.series import Series
from app.models.universe import Universe
from app.schemas.search import SearchResponse, SearchResultItem


def unified_search(
    db: Session,
    q: str = "",
    universe_id: int | None = None,
    series_id: int | None = None,
    entity_type: str | None = None,
    project_type: str | None = None,
    status: str | None = None,
    sort: str = "updated_desc",
    limit: int = 80,
) -> SearchResponse:
    query = (q or "").strip()
    pattern = f"%{query}%" if query else None
    kind_filter = (entity_type or "").strip().lower()
    items: list[SearchResultItem] = []

    # 1. Universes
    if kind_filter in ("", "universe") and not series_id and not project_type and not status:
        u_stmt = select(Universe)
        if universe_id is not None:
            u_stmt = u_stmt.where(Universe.id == universe_id)
        if pattern:
            u_stmt = u_stmt.where(
                Universe.name.ilike(pattern) | Universe.description.ilike(pattern)
            )
        for u in db.scalars(u_stmt.limit(limit)).all():
            items.append(
                SearchResultItem(
                    entity_type="universe",
                    display_type="Universe",
                    id=u.id,
                    title=u.name,
                    description=u.description,
                    universe_id=u.id,
                    universe_name=u.name,
                    updated_at=u.updated_at,
                )
            )

    # 2. Series
    if kind_filter in ("", "series") and not project_type:
        s_stmt = select(Series).options(joinedload(Series.universe))
        if universe_id is not None:
            s_stmt = s_stmt.where(Series.universe_id == universe_id)
        if series_id is not None:
            s_stmt = s_stmt.where(Series.id == series_id)
        if status and status.strip():
            s_stmt = s_stmt.where(Series.status == status.strip())
        if pattern:
            s_stmt = s_stmt.where(
                Series.name.ilike(pattern) | Series.description.ilike(pattern)
            )
        for s in db.scalars(s_stmt.limit(limit)).all():
            items.append(
                SearchResultItem(
                    entity_type="series",
                    display_type="Series",
                    id=s.id,
                    title=s.name,
                    description=s.description,
                    status=s.status,
                    universe_id=s.universe_id,
                    universe_name=s.universe.name if s.universe else None,
                    series_id=s.id,
                    series_name=s.name,
                    number_label=f"Series #{s.series_order}",
                    updated_at=s.updated_at,
                )
            )

    # 3. Projects & Books
    if kind_filter in ("", "book", "project"):
        p_stmt = select(Project).options(
            joinedload(Project.universe),
            joinedload(Project.series),
        )
        if kind_filter == "book":
            p_stmt = p_stmt.where(Project.series_id.is_not(None))
        elif kind_filter == "project":
            p_stmt = p_stmt.where(Project.series_id.is_(None))
        if universe_id is not None:
            p_stmt = p_stmt.where(Project.universe_id == universe_id)
        if series_id is not None:
            p_stmt = p_stmt.where(Project.series_id == series_id)
        if project_type and project_type.strip():
            p_stmt = p_stmt.where(Project.project_type == project_type.strip())
        if status and status.strip():
            p_stmt = p_stmt.where(Project.status == status.strip())
        if pattern:
            p_stmt = p_stmt.where(
                Project.title.ilike(pattern)
                | Project.description.ilike(pattern)
                | Project.genre.ilike(pattern)
                | Project.tags.ilike(pattern)
            )
        for p in db.scalars(p_stmt.limit(limit)).all():
            is_book = p.series_id is not None
            items.append(
                SearchResultItem(
                    entity_type="book" if is_book else "project",
                    display_type="Book" if is_book else p.project_type,
                    id=p.id,
                    title=p.title,
                    description=p.description,
                    status=p.status,
                    project_type=p.project_type,
                    universe_id=p.universe_id,
                    universe_name=p.universe.name if p.universe else None,
                    series_id=p.series_id,
                    series_name=p.series.name if p.series else None,
                    project_id=p.id,
                    project_title=p.title,
                    number_label=f"Book {p.book_number}" if (is_book and p.book_number) else None,
                    updated_at=p.updated_at,
                )
            )

    # 4. Parts
    if kind_filter in ("", "part") and not project_type:
        pt_stmt = (
            select(Part)
            .join(Project, Part.project_id == Project.id)
            .options(
                joinedload(Part.project).joinedload(Project.universe),
                joinedload(Part.project).joinedload(Project.series),
            )
        )
        if universe_id is not None:
            pt_stmt = pt_stmt.where(Project.universe_id == universe_id)
        if series_id is not None:
            pt_stmt = pt_stmt.where(Project.series_id == series_id)
        if status and status.strip():
            pt_stmt = pt_stmt.where(Part.status == status.strip())
        if pattern:
            pt_stmt = pt_stmt.where(
                Part.title.ilike(pattern) | Part.description.ilike(pattern)
            )
        for pt in db.scalars(pt_stmt.limit(limit)).all():
            proj = pt.project
            items.append(
                SearchResultItem(
                    entity_type="part",
                    display_type="Part",
                    id=pt.id,
                    title=pt.title,
                    description=pt.description,
                    status=pt.status,
                    universe_id=proj.universe_id if proj else None,
                    universe_name=proj.universe.name if (proj and proj.universe) else None,
                    series_id=proj.series_id if proj else None,
                    series_name=proj.series.name if (proj and proj.series) else None,
                    project_id=pt.project_id,
                    project_title=proj.title if proj else None,
                    number_label=f"Part {pt.part_number}",
                    updated_at=pt.updated_at,
                )
            )

    if sort == "title_asc":
        items.sort(key=lambda i: i.title.lower())
    elif sort == "title_desc":
        items.sort(key=lambda i: i.title.lower(), reverse=True)
    else:
        items.sort(key=lambda i: i.updated_at, reverse=True)

    trimmed = items[:limit]
    return SearchResponse(query=query, total=len(items), items=trimmed)
