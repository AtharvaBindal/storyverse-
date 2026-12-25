"""Service layer for Series CRUD, cover images, book reordering, and safe deletion."""

from __future__ import annotations

from sqlalchemy import func, select
from sqlalchemy.orm import Session, joinedload

from app.models.part import Part
from app.models.project import Project
from app.models.series import Series
from app.models.universe import Universe
from app.schemas.series import (
    SeriesAttachBookRequest,
    SeriesCreate,
    SeriesDeleteRequest,
    SeriesDeleteResponse,
    SeriesRead,
    SeriesUpdate,
)
from app.utils.file_utils import delete_cover_image_file, validate_and_save_cover_image
from app.utils.time_utils import utc_now


def _get_series_counts_map(db: Session, series_ids: list[int]) -> dict[int, tuple[int, int]]:
    """Return {series_id: (book_count, part_count)} in two batched queries."""
    if not series_ids:
        return {}
    books_map: dict[int, int] = {}
    for sid, cnt in db.execute(
        select(Project.series_id, func.count(Project.id))
        .where(Project.series_id.in_(series_ids))
        .group_by(Project.series_id)
    ).all():
        books_map[int(sid)] = int(cnt)

    parts_map: dict[int, int] = {}
    for sid, cnt in db.execute(
        select(Project.series_id, func.count(Part.id))
        .join(Part, Part.project_id == Project.id)
        .where(Project.series_id.in_(series_ids))
        .group_by(Project.series_id)
    ).all():
        parts_map[int(sid)] = int(cnt)

    return {sid: (books_map.get(sid, 0), parts_map.get(sid, 0)) for sid in series_ids}


def _to_series_read(series: Series, book_count: int = 0, part_count: int = 0) -> SeriesRead:
    return SeriesRead(
        id=series.id,
        universe_id=series.universe_id,
        universe_name=series.universe.name if series.universe else None,
        name=series.name,
        description=series.description,
        cover_image_path=series.cover_image_path,
        series_order=series.series_order,
        status=series.status,
        book_count=book_count,
        part_count=part_count,
        last_accessed_at=series.last_accessed_at,
        created_at=series.created_at,
        updated_at=series.updated_at,
    )


def list_series(
    db: Session,
    universe_id: int | None = None,
    status: str | None = None,
    search: str | None = None,
    sort: str = "order_asc",
    limit: int | None = None,
    offset: int = 0,
) -> list[SeriesRead]:
    stmt = select(Series).options(joinedload(Series.universe))
    if universe_id is not None:
        stmt = stmt.where(Series.universe_id == universe_id)
    if status and status.strip():
        stmt = stmt.where(Series.status == status.strip())
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        stmt = stmt.where(Series.name.ilike(pattern) | Series.description.ilike(pattern))

    sort_map = {
        "order_asc": Series.series_order.asc(),
        "updated_desc": Series.updated_at.desc(),
        "updated_asc": Series.updated_at.asc(),
        "created_desc": Series.created_at.desc(),
        "name_asc": func.lower(Series.name).asc(),
        "name_desc": func.lower(Series.name).desc(),
    }
    stmt = stmt.order_by(sort_map.get(sort, Series.series_order.asc()), Series.id.asc())
    if limit is not None:
        stmt = stmt.offset(offset).limit(limit)

    rows = list(db.scalars(stmt).all())
    counts_map = _get_series_counts_map(db, [s.id for s in rows])
    return [
        _to_series_read(s, counts_map.get(s.id, (0, 0))[0], counts_map.get(s.id, (0, 0))[1])
        for s in rows
    ]


def get_series_read(
    db: Session, series_id: int, touch_accessed: bool = False
) -> SeriesRead | None:
    series = db.scalar(
        select(Series).options(joinedload(Series.universe)).where(Series.id == series_id)
    )
    if series is None:
        return None
    if touch_accessed:
        series.last_accessed_at = utc_now()
        db.commit()
        db.refresh(series)
    counts_map = _get_series_counts_map(db, [series_id])
    book_count, part_count = counts_map.get(series_id, (0, 0))
    return _to_series_read(series, book_count, part_count)


def create_series(db: Session, data: SeriesCreate) -> SeriesRead:
    universe = db.get(Universe, data.universe_id)
    if universe is None:
        raise LookupError("Selected universe does not exist.")

    next_order = data.series_order
    if next_order is None:
        max_order = db.scalar(
            select(func.max(Series.series_order)).where(Series.universe_id == data.universe_id)
        )
        next_order = int(max_order or 0) + 1

    now = utc_now()
    series = Series(
        universe_id=data.universe_id,
        name=data.name,
        description=data.description,
        series_order=next_order,
        status=data.status,
        created_at=now,
        updated_at=now,
    )
    db.add(series)
    universe.updated_at = now
    db.commit()
    return get_series_read(db, series.id)  # type: ignore[return-value]


def update_series(db: Session, series_id: int, data: SeriesUpdate) -> SeriesRead | None:
    series = db.get(Series, series_id)
    if series is None:
        return None

    now = utc_now()
    changed = False
    old_universe_id = series.universe_id

    if data.universe_id is not None and data.universe_id != series.universe_id:
        target_uni = db.get(Universe, data.universe_id)
        if target_uni is None:
            raise LookupError("Selected universe does not exist.")
        series.universe_id = target_uni.id
        target_uni.updated_at = now
        # Keep books aligned with their series' parent universe
        books = list(db.scalars(select(Project).where(Project.series_id == series_id)).all())
        for b in books:
            b.universe_id = target_uni.id
            b.updated_at = now
        changed = True

    if data.name is not None:
        series.name = data.name
        changed = True
    if data.description is not None:
        series.description = data.description
        changed = True
    if data.series_order is not None:
        series.series_order = data.series_order
        changed = True
    if data.status is not None:
        series.status = data.status
        changed = True

    if changed:
        series.updated_at = now
        old_uni = db.get(Universe, old_universe_id)
        if old_uni is not None:
            old_uni.updated_at = now
        db.commit()

    return get_series_read(db, series_id)


def set_series_cover(
    db: Session, series_id: int, filename: str | None, content: bytes
) -> SeriesRead | None:
    series = db.get(Series, series_id)
    if series is None:
        return None

    old_path = series.cover_image_path
    new_path = validate_and_save_cover_image(filename, content)
    series.cover_image_path = new_path
    series.updated_at = utc_now()
    db.commit()

    if old_path and old_path != new_path:
        delete_cover_image_file(old_path)

    return get_series_read(db, series_id)


def remove_series_cover(db: Session, series_id: int) -> SeriesRead | None:
    series = db.get(Series, series_id)
    if series is None:
        return None

    old_path = series.cover_image_path
    series.cover_image_path = None
    series.updated_at = utc_now()
    db.commit()

    delete_cover_image_file(old_path)
    return get_series_read(db, series_id)


def attach_book_to_series(
    db: Session, series_id: int, data: SeriesAttachBookRequest
) -> Project:
    series = db.get(Series, series_id)
    if series is None:
        raise LookupError("Series not found.")

    project = db.get(Project, data.project_id)
    if project is None:
        raise LookupError("Project not found.")

    now = utc_now()
    book_num = data.book_number
    if book_num is None:
        max_num = db.scalar(
            select(func.max(Project.book_number)).where(
                Project.series_id == series_id, Project.id != project.id
            )
        )
        book_num = int(max_num or 0) + 1

    project.series_id = series.id
    project.universe_id = series.universe_id
    project.book_number = book_num
    project.updated_at = now
    series.updated_at = now
    db.commit()
    return project


def reorder_series_books(db: Session, series_id: int, project_ids: list[int]) -> list[int]:
    series = db.get(Series, series_id)
    if series is None:
        raise LookupError("Series not found.")

    books = list(db.scalars(select(Project).where(Project.series_id == series_id)).all())
    books_by_id = {b.id: b for b in books}

    invalid = [pid for pid in project_ids if pid not in books_by_id]
    if invalid:
        raise ValueError("One or more projects do not belong to this series.")

    now = utc_now()
    ordered_ids: list[int] = []
    seen: set[int] = set()
    for pid in project_ids:
        if pid not in seen:
            ordered_ids.append(pid)
            seen.add(pid)
    # Keep any unmentioned books appended deterministically
    for b in sorted(books, key=lambda x: (x.book_number or 999999, x.id)):
        if b.id not in seen:
            ordered_ids.append(b.id)

    for idx, pid in enumerate(ordered_ids, start=1):
        books_by_id[pid].book_number = idx
        books_by_id[pid].updated_at = now

    series.updated_at = now
    db.commit()
    return ordered_ids


def delete_series_safely(
    db: Session, series_id: int, request: SeriesDeleteRequest
) -> SeriesDeleteResponse:
    if not request.confirm:
        raise ValueError("Deletion requires explicit confirmation.")

    series = db.get(Series, series_id)
    if series is None:
        raise LookupError("Series not found.")

    books = list(db.scalars(select(Project).where(Project.series_id == series_id)).all())
    affected = len(books)
    now = utc_now()
    target_id: int | None = None
    covers_to_delete: list[str | None] = [series.cover_image_path]

    if request.mode == "move_books":
        if affected > 0:
            if request.target_series_id is None:
                raise ValueError("Select a destination series to move books into.")
            if request.target_series_id == series_id:
                raise ValueError("Cannot move books into the series being deleted.")
            target = db.get(Series, request.target_series_id)
            if target is None:
                raise LookupError("Destination series not found.")
            max_num = int(
                db.scalar(
                    select(func.max(Project.book_number)).where(Project.series_id == target.id)
                )
                or 0
            )
            for idx, book in enumerate(
                sorted(books, key=lambda b: (b.book_number or 999999, b.id)), start=1
            ):
                book.series_id = target.id
                book.universe_id = target.universe_id
                book.book_number = max_num + idx
                book.updated_at = now
            target.updated_at = now
            target_id = target.id
        message = (
            f"Deleted series '{series.name}' and moved {affected} book(s) safely."
            if affected
            else f"Deleted series '{series.name}'."
        )
    elif request.mode == "delete_books":
        for book in books:
            covers_to_delete.append(book.cover_image_path)
            db.delete(book)
        db.flush()
        message = (
            f"Deleted series '{series.name}' and {affected} book(s) (with their parts)."
            if affected
            else f"Deleted series '{series.name}'."
        )
    else:  # detach_books (default safe option)
        for book in books:
            book.series_id = None
            book.book_number = None
            book.updated_at = now
        db.flush()
        message = (
            f"Deleted series '{series.name}' and kept {affected} book(s) as standalone projects."
            if affected
            else f"Deleted series '{series.name}'."
        )

    series_name = series.name
    db.delete(series)
    db.commit()

    for path in covers_to_delete:
        delete_cover_image_file(path)

    return SeriesDeleteResponse(
        deleted_series_id=series_id,
        deleted_series_name=series_name,
        mode=request.mode,
        affected_books=affected,
        target_series_id=target_id,
        message=message,
    )
