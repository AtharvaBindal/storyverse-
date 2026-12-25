"""UTC timestamp utilities."""

from __future__ import annotations

from datetime import datetime, timezone


def utc_now() -> datetime:
    """Return a timezone-aware UTC datetime."""
    return datetime.now(timezone.utc)


def format_timestamp_for_filename(dt: datetime | None = None) -> str:
    """Format a timestamp suitable for safe Windows filenames."""
    value = dt or datetime.now()
    return value.strftime("%Y%m%d_%H%M%S_%f")[:-3]
