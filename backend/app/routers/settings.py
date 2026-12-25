"""Settings, Backup/Restore, JSON Export/Import, and local shutdown router."""

from __future__ import annotations

import json
import os
import signal
import threading
import time

from fastapi import APIRouter, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.schemas.settings import (
    BackupCreateRequest,
    BackupCreateResponse,
    BackupItem,
    ImportRequest,
    ImportSummary,
    RestoreRequest,
    RestoreResponse,
    SettingsFullResponse,
    SettingsRead,
    SettingsUpdate,
)
from app.services import backup_service, settings_service, transfer_service
from app.utils.time_utils import format_timestamp_for_filename

router = APIRouter(prefix="/api", tags=["Settings & Data"])


@router.get("/settings", response_model=SettingsFullResponse)
def read_settings(db: Session = Depends(get_db)) -> SettingsFullResponse:
    return settings_service.get_full_settings(db)


@router.patch("/settings", response_model=SettingsRead)
def update_settings(
    payload: SettingsUpdate,
    db: Session = Depends(get_db),
) -> SettingsRead:
    return settings_service.update_settings(db, payload)


@router.get("/backups", response_model=list[BackupItem])
def list_backups() -> list[BackupItem]:
    return backup_service.list_backups()


@router.post("/backups", response_model=BackupCreateResponse)
def create_backup(payload: BackupCreateRequest | None = None) -> BackupCreateResponse:
    custom_dir = payload.custom_directory if payload else None
    try:
        item = backup_service.create_backup(custom_directory=custom_dir)
    except (ValueError, FileNotFoundError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return BackupCreateResponse(
        backup=item,
        message=f"Backup created successfully at {item.path}.",
    )


@router.get("/backups/{filename}/download")
def download_backup(filename: str):
    try:
        path = backup_service.resolve_backup_path(filename)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    return FileResponse(
        path=path,
        filename=path.name,
        media_type="application/octet-stream",
    )


@router.post("/backups/restore", response_model=RestoreResponse)
def restore_backup(payload: RestoreRequest) -> RestoreResponse:
    try:
        return backup_service.restore_from_backup_filename(payload.filename, payload.confirm)
    except FileNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/backups/restore-upload", response_model=RestoreResponse)
async def restore_uploaded_backup(
    file: UploadFile = File(...),
    confirm: bool = Form(default=False),
) -> RestoreResponse:
    content = await file.read(100 * 1024 * 1024 + 1)  # 100 MB safety ceiling
    if len(content) > 100 * 1024 * 1024:
        raise HTTPException(status_code=400, detail="Uploaded backup exceeds 100 MB limit.")
    try:
        return backup_service.restore_from_uploaded_bytes(file.filename, content, confirm)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get("/data/export")
def export_data(db: Session = Depends(get_db)):
    payload = transfer_service.export_all_data(db)
    filename = f"storyverse_export_{format_timestamp_for_filename()}.json"
    content = json.dumps(payload.model_dump(mode="json"), indent=2, ensure_ascii=False)
    return JSONResponse(
        content=json.loads(content),
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.post("/data/import", response_model=ImportSummary)
def import_data(
    payload: ImportRequest,
    db: Session = Depends(get_db),
) -> ImportSummary:
    try:
        return transfer_service.import_data(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/system/shutdown")
def shutdown_server(request: Request) -> dict:
    """Gracefully shut down the local Storyverse server (localhost only)."""
    client_host = request.client.host if request.client else ""
    if client_host not in ("127.0.0.1", "::1", "localhost"):
        raise HTTPException(status_code=403, detail="Shutdown is only allowed from localhost.")

    def _terminate() -> None:
        time.sleep(0.35)
        try:
            os.kill(os.getpid(), signal.SIGINT)
        except OSError:
            os._exit(0)

    threading.Thread(target=_terminate, daemon=True).start()
    return {"message": "Storyverse server is shutting down safely."}
