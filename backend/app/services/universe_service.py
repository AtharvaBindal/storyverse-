"""Service layer for Universe CRUD, counts, hierarchy tree, cover images, and safe deletion."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.part import Part
from app.models.project import Project
from app.models.series import Series
from app.models.universe import Universe
from app.schemas.universe import (
    TreePartNode,
    TreeProjectNode,
    TreeSeriesNode,
    UniverseCreate,
    UniverseDeleteRequest,
    UniverseDeleteResponse,
    UniverseRead,
    UniverseTreeResponse,
    UniverseUpdate,
)
from app.utils.file_utils import delete_cover_image_file, validate_and_save_cover_image
from app.utils.time_utils import utc_now


def _get_universe_counts_map(db: Session, universe_ids: list[int] | None = None) -> dict[int, dict[str, int]]:
    """Compute aggregated counts efficiently in batched SQL queries (avoids N+1)."""
    counts: dict[int, dict[str, int]] = {}

    def ensure(uid: int) -> dict[str, int]:
        return counts.setdefault(
            uid,
            {"series": 0, "books": 0, "standalone": 0, "projects": 0, "parts": 0},
        )

    # Series count
    s_stmt = select(Series.universe_id, func.count(Series.id)).group_by(Series.universe_id)
    if universe_ids is not None:
        if not universe_ids:
            return counts
        s_stmt = s_stmt.where(Series.universe_id.in_(universe_ids))
    for uid, total in db.execute(s_stmt).all():
        ensure(int(uid))["series"] = int(total)

    # Project counts (books vs standalone)
    p_stmt = (
        select(
            Project.universe_id,
            Project.series_id.is_not(None).label("is_book"),
            func.count(Project.id),
        )
        .where(Project.universe_id.is_not(None))
        .group_by(Project.universe_id, Project.series_id.is_not(None))
    )
    if universe_ids is not None:
        p_stmt = p_stmt.where(Project.universe_id.in_(universe_ids))
    for uid, is_book, total in db.execute(p_stmt).all():
        bucket = ensure(int(uid))
        t = int(total)
        bucket["projects"] += t
        if is_book:
            bucket["books"] += t
        else:
            bucket["standalone"] += t

    # Part count via Project join
    pt_stmt = (
        select(Project.universe_id, func.count(Part.id))
        .join(Part, Part.project_id == Project.id)
        .where(Project.universe_id.is_not(None))
        .group_by(Project.universe_id)
    )
    if universe_ids is not None:
        pt_stmt = pt_stmt.where(Project.universe_id.in_(universe_ids))
    for uid, total in db.execute(pt_stmt).all():
        ensure(int(uid))["parts"] = int(total)

    return counts


def _to_universe_read(universe: Universe, bucket: dict[str, int] | None = None) -> UniverseRead:
    c = bucket or {"series": 0, "books": 0, "standalone": 0, "projects": 0, "parts": 0}
    return UniverseRead(
        id=universe.id,
        name=universe.name,
        description=universe.description,
        cover_image_path=universe.cover_image_path,
        project_count=c["projects"],
        series_count=c["series"],
        book_count=c["books"],
        standalone_count=c["standalone"],
        part_count=c["parts"],
        last_accessed_at=universe.last_accessed_at,
        created_at=universe.created_at,
        updated_at=universe.updated_at,
    )


def list_universes(
    db: Session,
    search: str | None = None,
    sort: str = "updated_desc",
    limit: int | None = None,
    offset: int = 0,
) -> list[UniverseRead]:
    """List universes with batched hierarchy counts, search, and sorting."""
    stmt = select(Universe)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            Universe.name.ilike(pattern) | Universe.description.ilike(pattern)
        )

    sort_map = {
        "updated_desc": Universe.updated_at.desc(),
        "updated_asc": Universe.updated_at.asc(),
        "created_desc": Universe.created_at.desc(),
        "created_asc": Universe.created_at.asc(),
        "name_asc": func.lower(Universe.name).asc(),
        "name_desc": func.lower(Universe.name).desc(),
    }
    if sort != "projects_desc":
        stmt = stmt.order_by(sort_map.get(sort, Universe.updated_at.desc()), Universe.id.desc())
        if limit is not None:
            stmt = stmt.offset(offset).limit(limit)

    universes = list(db.scalars(stmt).all())
    counts_map = _get_universe_counts_map(db, [u.id for u in universes])
    result = [_to_universe_read(u, counts_map.get(u.id)) for u in universes]

    if sort == "projects_desc":
        result.sort(key=lambda u: (u.project_count, u.series_count, u.id), reverse=True)
        if limit is not None:
            result = result[offset : offset + limit]
    return result


def get_universe_read(
    db: Session, universe_id: int, touch_accessed: bool = False
) -> UniverseRead | None:
    universe = db.get(Universe, universe_id)
    if universe is None:
        return None
    if touch_accessed:
        universe.last_accessed_at = utc_now()
        db.commit()
        db.refresh(universe)
    counts_map = _get_universe_counts_map(db, [universe_id])
    return _to_universe_read(universe, counts_map.get(universe_id))


def get_universe_tree(db: Session, universe_id: int) -> UniverseTreeResponse | None:
    """Build the collapsible hierarchy tree efficiently with eager-loaded parts."""
    uni_read = get_universe_read(db, universe_id, touch_accessed=False)
    if uni_read is None:
        return None

    series_rows = list(
        db.scalars(
            select(Series)
            .where(Series.universe_id == universe_id)
            .order_by(Series.series_order.asc(), Series.id.asc())
        ).all()
    )

    project_rows = list(
        db.scalars(
            select(Project)
            .options(joinedload(Project.parts))
            .where(Project.universe_id == universe_id)
            .order_by(
                Project.book_number.asc().nulls_last(),
                func.lower(Project.title).asc(),
                Project.id.asc(),
            )
        )
        .unique()
        .all()
    )

    books_by_series: dict[int, list[TreeProjectNode]] = {}
    standalone_nodes: list[TreeProjectNode] = []

    for proj in project_rows:
        sorted_parts = sorted(proj.parts, key=lambda pt: (pt.part_number, pt.id))
        node = TreeProjectNode(
            id=proj.id,
            title=proj.title,
            project_type=proj.project_type,
            status=proj.status,
            book_number=proj.book_number,
            part_count=len(sorted_parts),
            parts=[
                TreePartNode(
                    id=pt.id,
                    title=pt.title,
                    part_number=pt.part_number,
                    status=pt.status,
                    description=pt.description,
                )
                for pt in sorted_parts
            ],
        )
        if proj.series_id is not None:
            books_by_series.setdefault(proj.series_id, []).append(node)
        else:
            standalone_nodes.append(node)

    series_nodes = [
        TreeSeriesNode(
            id=s.id,
            name=s.name,
            series_order=s.series_order,
            status=s.status,
            book_count=len(books_by_series.get(s.id, [])),
            books=books_by_series.get(s.id, []),
        )
        for s in series_rows
    ]

    return UniverseTreeResponse(
        universe=uni_read,
        series=series_nodes,
        standalone_projects=standalone_nodes,
    )


def create_universe(db: Session, data: UniverseCreate) -> UniverseRead:
    now = utc_now()
    universe = Universe(
        name=data.name,
        description=data.description,
        created_at=now,
        updated_at=now,
    )
    db.add(universe)
    db.commit()
    db.refresh(universe)
    return _to_universe_read(universe)


def update_universe(
    db: Session, universe_id: int, data: UniverseUpdate
) -> UniverseRead | None:
    universe = db.get(Universe, universe_id)
    if universe is None:
        return None

    changed = False
    if data.name is not None:
        universe.name = data.name
        changed = True
    if data.description is not None:
        universe.description = data.description
        changed = True

    if changed:
        universe.updated_at = utc_now()
        db.commit()
        db.refresh(universe)

    counts_map = _get_universe_counts_map(db, [universe_id])
    return _to_universe_read(universe, counts_map.get(universe_id))


def set_universe_cover(
    db: Session, universe_id: int, filename: str | None, content: bytes
) -> UniverseRead | None:
    universe = db.get(Universe, universe_id)
    if universe is None:
        return None

    old_path = universe.cover_image_path
    new_path = validate_and_save_cover_image(filename, content)
    universe.cover_image_path = new_path
    universe.updated_at = utc_now()
    db.commit()
    db.refresh(universe)

    if old_path and old_path != new_path:
        delete_cover_image_file(old_path)

    counts_map = _get_universe_counts_map(db, [universe_id])
    return _to_universe_read(universe, counts_map.get(universe_id))


def remove_universe_cover(db: Session, universe_id: int) -> UniverseRead | None:
    universe = db.get(Universe, universe_id)
    if universe is None:
        return None

    old_path = universe.cover_image_path
    universe.cover_image_path = None
    universe.updated_at = utc_now()
    db.commit()
    db.refresh(universe)

    delete_cover_image_file(old_path)

    counts_map = _get_universe_counts_map(db, [universe_id])
    return _to_universe_read(universe, counts_map.get(universe_id))


def delete_universe_safely(
    db: Session, universe_id: int, request: UniverseDeleteRequest
) -> UniverseDeleteResponse:
    """Safely delete a universe without silently destroying associated projects or series."""
    if not request.confirm:
        raise ValueError("Deletion requires explicit confirmation.")

    universe = db.get(Universe, universe_id)
    if universe is None:
        raise LookupError("Universe not found.")

    series_list = list(db.scalars(select(Series).where(Series.universe_id == universe_id)).all())
    projects = list(db.scalars(select(Project).where(Project.universe_id == universe_id)).all())
    affected_projects = len(projects)
    affected_series = len(series_list)
    now = utc_now()
    target_id: int | None = None
    cover_files_to_delete: list[str | None] = [universe.cover_image_path]

    if request.mode == "reassign":
        if affected_projects > 0 or affected_series > 0:
            if request.target_universe_id is None:
                raise ValueError("Select a destination universe to move content into.")
            if request.target_universe_id == universe_id:
                raise ValueError("Cannot move content into the universe being deleted.")
            target = db.get(Universe, request.target_universe_id)
            if target is None:
                raise LookupError("Destination universe not found.")
            for s in series_list:
                s.universe_id = target.id
                s.updated_at = now
            for p in projects:
                p.universe_id = target.id
                p.updated_at = now
            target.updated_at = now
            target_id = target.id
        message = (
            f"Deleted '{universe.name}' and moved {affected_series} series and "
            f"{affected_projects} project(s) safely."
            if (affected_series or affected_projects)
            else f"Deleted '{universe.name}'."
        )
    elif request.mode == "delete_projects":
        for p in projects:
            cover_files_to_delete.append(p.cover_image_path)
            db.delete(p)
        db.flush()
        for s in series_list:
            cover_files_to_delete.append(s.cover_image_path)
            db.delete(s)
        db.flush()
        message = (
            f"Deleted '{universe.name}', {affected_series} series, and "
            f"{affected_projects} project(s) (including their parts)."
            if (affected_series or affected_projects)
            else f"Deleted '{universe.name}'."
        )
    else:  # unassign (projects stay completely safe; series containers removed after detaching)
        for p in projects:
            p.series_id = None
            p.book_number = None
            p.universe_id = None
            p.updated_at = now
        db.flush()
        for s in series_list:
            cover_files_to_delete.append(s.cover_image_path)
            db.delete(s)
        db.flush()
        parts_msg = f"kept {affected_projects} project(s) as Unassigned"
        if affected_series:
            parts_msg += f" and removed {affected_series} empty series container(s)"
        message = (
            f"Deleted '{universe.name}' and {parts_msg}."
            if (affected_projects or affected_series)
            else f"Deleted '{universe.name}'."
        )

    universe_name = universe.name
    db.delete(universe)
    db.commit()

    for path in cover_files_to_delete:
        delete_cover_image_file(path)

    return UniverseDeleteResponse(
        deleted_universe_id=universe_id,
        deleted_universe_name=universe_name,
        mode=request.mode,
        affected_projects=affected_projects,
        affected_series=affected_series,
        target_universe_id=target_id,
        message=message,
    )
