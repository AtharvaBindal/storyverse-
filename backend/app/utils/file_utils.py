"""File handling, image validation, and storage measurement utilities."""

from __future__ import annotations

import uuid
from pathlib import Path

from app.config import ALLOWED_IMAGE_EXTENSIONS, MAX_COVER_IMAGE_BYTES, UPLOAD_DIR


def _detect_image_type(content: bytes) -> str | None:
    """Inspect magic bytes to confirm uploaded bytes match a supported image format."""
    if content.startswith(b"\x89PNG\r\n\x1a\n"):
        return ".png"
    if content.startswith(b"\xff\xd8\xff"):
        return ".jpg"
    if content.startswith(b"GIF87a") or content.startswith(b"GIF89a"):
        return ".gif"
    if len(content) >= 12 and content[:4] == b"RIFF" and content[8:12] == b"WEBP":
        return ".webp"
    return None


def validate_and_save_cover_image(filename: str | None, content: bytes) -> str:
    """Validate an uploaded cover image and save it safely under UPLOAD_DIR.

    Returns the public relative URL path (e.g. '/uploads/<uuid>.png').
    """
    if not content:
        raise ValueError("Uploaded image file is empty.")
    if len(content) > MAX_COVER_IMAGE_BYTES:
        max_mb = MAX_COVER_IMAGE_BYTES // (1024 * 1024)
        raise ValueError(f"Cover image must be {max_mb} MB or smaller.")

    ext = Path(filename or "").suffix.lower()
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_IMAGE_EXTENSIONS.keys()))
        raise ValueError(f"Unsupported image format. Allowed formats: {allowed}.")

    detected = _detect_image_type(content)
    if detected is None:
        raise ValueError("The uploaded file does not appear to be a valid image.")

    # Prefer the detected canonical extension to avoid mismatched extensions.
    final_ext = ".jpg" if detected == ".jpg" and ext in (".jpg", ".jpeg") else detected
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    safe_name = f"universe_{uuid.uuid4().hex}{final_ext}"
    destination = (UPLOAD_DIR / safe_name).resolve()
    if destination.parent != UPLOAD_DIR.resolve():
        raise ValueError("Invalid upload path.")

    destination.write_bytes(content)
    return f"/uploads/{safe_name}"


def delete_cover_image_file(cover_image_path: str | None) -> None:
    """Safely delete a managed cover image file if it exists under UPLOAD_DIR."""
    if not cover_image_path or not cover_image_path.startswith("/uploads/"):
        return
    filename = Path(cover_image_path).name
    if not filename:
        return
    target = (UPLOAD_DIR / filename).resolve()
    if target.parent != UPLOAD_DIR.resolve():
        return
    if target.is_file():
        try:
            target.unlink()
        except OSError:
            pass


def get_file_size_bytes(path: Path) -> int:
    """Return file size in bytes, or 0 if the file does not exist."""
    try:
        return path.stat().st_size if path.is_file() else 0
    except OSError:
        return 0


def get_directory_size_bytes(directory: Path) -> int:
    """Measure the combined size of all regular files inside a directory."""
    if not directory.is_dir():
        return 0
    total = 0
    try:
        for entry in directory.rglob("*"):
            if entry.is_file():
                try:
                    total += entry.stat().st_size
                except OSError:
                    continue
    except OSError:
        return total
    return total


def format_bytes(num_bytes: int) -> str:
    """Format a byte count into a human-readable string."""
    if num_bytes < 0:
        return "0 B"
    if num_bytes < 1024:
        return f"{num_bytes} B"
    units = ("KB", "MB", "GB", "TB")
    value = float(num_bytes)
    for unit in units:
        value /= 1024.0
        if value < 1024.0 or unit == units[-1]:
            return f"{value:.1f} {unit}" if value < 100 else f"{value:.0f} {unit}"
    return f"{num_bytes} B"


def is_safe_sqlite_filename(filename: str) -> bool:
    """Verify a filename has no directory traversal and ends with .db."""
    if not filename or filename != Path(filename).name:
        return False
    if ".." in filename or "/" in filename or "\\" in filename:
        return False
    return filename.lower().endswith(".db")
