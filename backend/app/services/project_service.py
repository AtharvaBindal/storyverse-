"""Service layer for Project / Book CRUD, cover images, series linking, and filtering."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.part import Part
from app.models.project import Project
from app.models.series import Series
from app.models.universe import Universe
from app.schemas.project import ProjectCreate, ProjectRead, ProjectUpdate
from app.utils.file_utils import delete_cover_image_file, validate_and_save_cover_image
from app.utils.time_utils import utc_now


def _get_part_counts_map(db: Session, project_ids: list[int]) -> dict[int, int]:
    if not project_ids:
        return {}
    return {
        int(pid): int(cnt)
        for pid, cnt in db.execute(
            select(Part.project_id, func.count(Part.id))
            .where(Part.project_id.in_(project_ids))
            .group_by(Part.project_id)
        ).all()
    }


def to_project_read(project: Project, part_count: int = 0) -> ProjectRead:
    return ProjectRead(
        id=project.id,
        universe_id=project.universe_id,
        universe_name=project.universe.name if project.universe else None,
        series_id=project.series_id,
        series_name=project.series.name if project.series else None,
        book_number=project.book_number,
        title=project.title,
        description=project.description,
        project_type=project.project_type,
        status=project.status,
        cover_image_path=project.cover_image_path,
        genre=project.genre,
        tags=project.tags,
        start_date=project.start_date,
        target_completion_date=project.target_completion_date,
        part_count=part_count,
        is_series_book=project.series_id is not None,
        last_accessed_at=project.last_accessed_at,
        created_at=project.created_at,
        updated_at=project.updated_at,
    )


def list_projects(
    db: Session,
    universe_id: int | None = None,
    unassigned_only: bool = False,
    series_id: int | None = None,
    standalone_only: bool = False,
    project_type: str | None = None,
    status: str | None = None,
    search: str | None = None,
    sort: str = "updated_desc",
    limit: int | None = None,
    offset: int = 0,
) -> list[ProjectRead]:
    stmt = select(Project).options(
        joinedload(Project.universe),
        joinedload(Project.series),
    )

    if unassigned_only:
        stmt = stmt.where(Project.universe_id.is_(None))
    elif universe_id is not None:
        stmt = stmt.where(Project.universe_id == universe_id)

    if standalone_only:
        stmt = stmt.where(Project.series_id.is_(None))
    elif series_id is not None:
        stmt = stmt.where(Project.series_id == series_id)

    if project_type and project_type.strip():
        stmt = stmt.where(Project.project_type == project_type.strip())

    if status and status.strip():
        stmt = stmt.where(Project.status == status.strip())

    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(
            Project.title.ilike(pattern)
            | Project.description.ilike(pattern)
            | Project.genre.ilike(pattern)
            | Project.tags.ilike(pattern)
        )

    sort_map = {
        "updated_desc": Project.updated_at.desc(),
        "updated_asc": Project.updated_at.asc(),
        "created_desc": Project.created_at.desc(),
        "created_asc": Project.created_at.asc(),
        "title_asc": func.lower(Project.title).asc(),
        "title_desc": func.lower(Project.title).desc(),
        "type_asc": func.lower(Project.project_type).asc(),
        "book_order": Project.book_number.asc().nulls_last(),
    }
    order_clause = sort_map.get(sort, Project.updated_at.desc())
    stmt = stmt.order_by(order_clause, Project.id.asc() if sort == "book_order" else Project.id.desc())

    if limit is not None:
        stmt = stmt.offset(offset).limit(limit)

    projects = list(db.scalars(stmt).all())
    counts = _get_part_counts_map(db, [p.id for p in projects])
    return [to_project_read(p, counts.get(p.id, 0)) for p in projects]


def get_project_read(
    db: Session, project_id: int, touch_accessed: bool = False
) -> ProjectRead | None:
    stmt = (
        select(Project)
        .options(joinedload(Project.universe), joinedload(Project.series))
        .where(Project.id == project_id)
    )
    project = db.scalar(stmt)
    if project is None:
        return None
    if touch_accessed:
        project.last_accessed_at = utc_now()
        db.commit()
        db.refresh(project)
    counts = _get_part_counts_map(db, [project_id])
    return to_project_read(project, counts.get(project_id, 0))


def _next_book_number(db: Session, series_id: int, exclude_project_id: int | None = None) -> int:
    stmt = select(func.max(Project.book_number)).where(Project.series_id == series_id)
    if exclude_project_id is not None:
        stmt = stmt.where(Project.id != exclude_project_id)
    return int(db.scalar(stmt) or 0) + 1


def create_project(db: Session, data: ProjectCreate) -> ProjectRead:
    universe: Universe | None = None
    series: Series | None = None
    universe_id = data.universe_id
    book_number = data.book_number

    if data.series_id is not None:
        series = db.get(Series, data.series_id)
        if series is None:
            raise LookupError("Selected series does not exist.")
        # Always keep project's universe aligned with its parent series
        universe_id = series.universe_id
        if book_number is None:
            book_number = _next_book_number(db, series.id)
        universe = db.get(Universe, universe_id)
    elif universe_id is not None:
        universe = db.get(Universe, universe_id)
        if universe is None:
            raise LookupError("Selected universe does not exist.")

    now = utc_now()
    project = Project(
        title=data.title,
        description=data.description,
        universe_id=universe_id,
        series_id=series.id if series else None,
        book_number=book_number if series else None,
        project_type=data.project_type,
        status=data.status,
        genre=data.genre,
        tags=data.tags,
        start_date=data.start_date,
        target_completion_date=data.target_completion_date,
        created_at=now,
        updated_at=now,
    )
    db.add(project)
    if series is not None:
        series.updated_at = now
    if universe is not None:
        universe.updated_at = now
    db.commit()
    return get_project_read(db, project.id)  # type: ignore[return-value]


def update_project(db: Session, project_id: int, data: ProjectUpdate) -> ProjectRead | None:
    project = db.get(Project, project_id)
    if project is None:
        return None

    now = utc_now()
    changed = False
    old_universe_id = project.universe_id
    old_series_id = project.series_id

    for field_name in ("title", "description", "project_type", "status", "genre", "tags"):
        val = getattr(data, field_name)
        if val is not None:
            setattr(project, field_name, val)
            changed = True

    if data.clear_start_date:
        project.start_date = None
        changed = True
    elif data.start_date is not None:
        project.start_date = data.start_date
        changed = True

    if data.clear_target_completion_date:
        project.target_completion_date = None
        changed = True
    elif data.target_completion_date is not None:
        project.target_completion_date = data.target_completion_date
        changed = True

    # Handle series/universe changes safely without losing any project data
    if data.detach_series:
        project.series_id = None
        project.book_number = None
        changed = True
    elif data.series_id is not None:
        target_series = db.get(Series, data.series_id)
        if target_series is None:
            raise LookupError("Selected series does not exist.")
        if project.series_id != target_series.id:
            project.series_id = target_series.id
            project.book_number = data.book_number or _next_book_number(
                db, target_series.id, exclude_project_id=project.id
            )
        elif data.book_number is not None:
            project.book_number = data.book_number
        project.universe_id = target_series.universe_id
        target_series.updated_at = now
        changed = True
    elif data.book_number is not None and project.series_id is not None:
        project.book_number = data.book_number
        changed = True

    if data.unassign_universe:
        project.universe_id = None
        project.series_id = None
        project.book_number = None
        changed = True
    elif data.universe_id is not None and data.series_id is None:
        target_uni = db.get(Universe, data.universe_id)
        if target_uni is None:
            raise LookupError("Selected universe does not exist.")
        if project.universe_id != target_uni.id:
            # Moving a project to another universe detaches it from old universe's series
            if project.series_id is not None and not data.detach_series:
                cur_series = db.get(Series, project.series_id)
                if cur_series is not None and cur_series.universe_id != target_uni.id:
                    project.series_id = None
                    project.book_number = None
            project.universe_id = target_uni.id
            target_uni.updated_at = now
            changed = True

    if changed:
        project.updated_at = now
        if old_series_id and old_series_id != project.series_id:
            old_s = db.get(Series, old_series_id)
            if old_s is not None:
                old_s.updated_at = now
        if old_universe_id and old_universe_id != project.universe_id:
            old_u = db.get(Universe, old_universe_id)
            if old_u is not None:
                old_u.updated_at = now
        db.commit()

    return get_project_read(db, project_id)


def set_project_cover(
    db: Session, project_id: int, filename: str | None, content: bytes
) -> ProjectRead | None:
    project = db.get(Project, project_id)
    if project is None:
        return None
    old_path = project.cover_image_path
    new_path = validate_and_save_cover_image(filename, content)
    project.cover_image_path = new_path
    project.updated_at = utc_now()
    db.commit()
    if old_path and old_path != new_path:
        delete_cover_image_file(old_path)
    return get_project_read(db, project_id)


def remove_project_cover(db: Session, project_id: int) -> ProjectRead | None:
    project = db.get(Project, project_id)
    if project is None:
        return None
    old_path = project.cover_image_path
    project.cover_image_path = None
    project.updated_at = utc_now()
    db.commit()
    delete_cover_image_file(old_path)
    return get_project_read(db, project_id)


def delete_project(db: Session, project_id: int) -> ProjectRead | None:
    project = db.scalar(
        select(Project)
        .options(joinedload(Project.universe), joinedload(Project.series))
        .where(Project.id == project_id)
    )
    if project is None:
        return None

    counts = _get_part_counts_map(db, [project_id])
    snapshot = to_project_read(project, counts.get(project_id, 0))
    cover_path = project.cover_image_path
    db.delete(project)
    db.commit()
    delete_cover_image_file(cover_path)
    return snapshot
