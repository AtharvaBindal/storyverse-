"""Service layer for Part CRUD and atomic ordering within a Project/Book."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.part import Part
from app.models.project import Project
from app.schemas.part import PartCreate, PartRead, PartUpdate
from app.utils.time_utils import utc_now


def _to_part_read(part: Part) -> PartRead:
    proj = part.project
    uni = proj.universe if proj else None
    ser = proj.series if proj else None
    return PartRead(
        id=part.id,
        project_id=part.project_id,
        project_title=proj.title if proj else None,
        series_id=proj.series_id if proj else None,
        series_name=ser.name if ser else None,
        universe_id=proj.universe_id if proj else None,
        universe_name=uni.name if uni else None,
        title=part.title,
        description=part.description,
        part_number=part.part_number,
        status=part.status,
        created_at=part.created_at,
        updated_at=part.updated_at,
    )


def list_parts(
    db: Session,
    project_id: int | None = None,
    status: str | None = None,
    search: str | None = None,
    sort: str = "order_asc",
    limit: int | None = None,
    offset: int = 0,
) -> list[PartRead]:
    stmt = select(Part).options(
        joinedload(Part.project).joinedload(Project.universe),
        joinedload(Part.project).joinedload(Project.series),
    )
    if project_id is not None:
        stmt = stmt.where(Part.project_id == project_id)
    if status and status.strip():
        stmt = stmt.where(Part.status == status.strip())
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Part.title.ilike(pattern) | Part.description.ilike(pattern))

    sort_map = {
        "order_asc": Part.part_number.asc(),
        "order_desc": Part.part_number.desc(),
        "updated_desc": Part.updated_at.desc(),
        "title_asc": func.lower(Part.title).asc(),
        "title_desc": func.lower(Part.title).desc(),
    }
    stmt = stmt.order_by(sort_map.get(sort, Part.part_number.asc()), Part.id.asc())
    if limit is not None:
        stmt = stmt.offset(offset).limit(limit)

    return [_to_part_read(pt) for pt in db.scalars(stmt).all()]


def get_part_read(db: Session, part_id: int) -> PartRead | None:
    part = db.scalar(
        select(Part)
        .options(
            joinedload(Part.project).joinedload(Project.universe),
            joinedload(Part.project).joinedload(Project.series),
        )
        .where(Part.id == part_id)
    )
    return _to_part_read(part) if part else None


def create_part(db: Session, data: PartCreate) -> PartRead:
    project = db.get(Project, data.project_id)
    if project is None:
        raise LookupError("Parent project not found.")

    part_num = data.part_number
    if part_num is None:
        max_num = db.scalar(
            select(func.max(Part.part_number)).where(Part.project_id == data.project_id)
        )
        part_num = int(max_num or 0) + 1

    now = utc_now()
    part = Part(
        project_id=data.project_id,
        title=data.title,
        description=data.description,
        part_number=part_num,
        status=data.status,
        created_at=now,
        updated_at=now,
    )
    db.add(part)
    project.updated_at = now
    db.commit()
    return get_part_read(db, part.id)  # type: ignore[return-value]


def update_part(db: Session, part_id: int, data: PartUpdate) -> PartRead | None:
    part = db.get(Part, part_id)
    if part is None:
        return None

    now = utc_now()
    changed = False
    for field_name in ("title", "description", "part_number", "status"):
        val = getattr(data, field_name)
        if val is not None:
            setattr(part, field_name, val)
            changed = True

    if changed:
        part.updated_at = now
        proj = db.get(Project, part.project_id)
        if proj is not None:
            proj.updated_at = now
        db.commit()

    return get_part_read(db, part_id)


def reorder_parts(db: Session, project_id: int, part_ids: list[int]) -> list[PartRead]:
    project = db.get(Project, project_id)
    if project is None:
        raise LookupError("Project not found.")

    parts = list(db.scalars(select(Part).where(Part.project_id == project_id)).all())
    by_id = {pt.id: pt for pt in parts}

    invalid = [pid for pid in part_ids if pid not in by_id]
    if invalid:
        raise ValueError("One or more parts do not belong to this project.")

    now = utc_now()
    ordered_ids: list[int] = []
    seen: set[int] = set()
    for pid in part_ids:
        if pid not in seen:
            ordered_ids.append(pid)
            seen.add(pid)
    for pt in sorted(parts, key=lambda x: (x.part_number, x.id)):
        if pt.id not in seen:
            ordered_ids.append(pt.id)

    for idx, pid in enumerate(ordered_ids, start=1):
        by_id[pid].part_number = idx
        by_id[pid].updated_at = now

    project.updated_at = now
    db.commit()
    return list_parts(db, project_id=project_id, sort="order_asc")


def delete_part(db: Session, part_id: int) -> PartRead | None:
    part = db.scalar(
        select(Part)
        .options(
            joinedload(Part.project).joinedload(Project.universe),
            joinedload(Part.project).joinedload(Project.series),
        )
        .where(Part.id == part_id)
    )
    if part is None:
        return None

    snapshot = _to_part_read(part)
    project_id = part.project_id
    db.delete(part)
    db.flush()

    # Keep remaining parts sequentially numbered (1, 2, 3...)
    remaining = list(
        db.scalars(
            select(Part)
            .where(Part.project_id == project_id)
            .order_by(Part.part_number.asc(), Part.id.asc())
        ).all()
    )
    for idx, item in enumerate(remaining, start=1):
        item.part_number = idx

    proj = db.get(Project, project_id)
    if proj is not None:
        proj.updated_at = utc_now()
    db.commit()
    return snapshot
