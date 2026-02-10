import os
import re
import uuid
import logging
import threading

from fastapi import APIRouter, HTTPException, UploadFile, File, Depends
from sqlalchemy.orm import Session

from database import get_db
from services.file_parser import parse_file
from models.user import User
from models.project import Project
from services.auth_service import get_current_user
from utils.aws_s3 import get_s3_client
from utils.local_storage import local_path_for_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/projects", tags=["uploads"])

MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB


def _safe_folder_name(name: str) -> str:
    """Sanitize a project name for use in S3 key paths."""
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9_\-]+", "-", name)
    name = re.sub(r"-+", "-", name).strip("-")
    return name or "unnamed"


def _upload_to_s3_background(contents: bytes, s3_key: str):
    """Upload file bytes to S3 in a background thread."""
    try:
        s3 = get_s3_client()
        s3.upload_file(contents, s3_key)
        logger.info("Background S3 upload complete: %s", s3_key)
    except Exception:
        logger.exception("Background S3 upload failed: %s", s3_key)


def _build_combined_preview(files: list) -> dict | None:
    """Merge individual file previews into a combined preview for the project."""
    if not files:
        return None

    all_columns = {}
    total_rows = 0
    total_size = 0
    all_preview_rows = []
    file_names = []

    for f in files:
        p = f["file_preview"]
        total_rows += p["row_count"]
        total_size += p["file_size_bytes"]
        file_names.append(p["file_name"])
        for col in p["columns"]:
            if col["name"] not in all_columns:
                all_columns[col["name"]] = col
        all_preview_rows.extend(p["preview_rows"][:5])

    return {
        "file_name": ", ".join(file_names),
        "file_size_bytes": total_size,
        "row_count": total_rows,
        "column_count": len(all_columns),
        "columns": list(all_columns.values()),
        "preview_rows": all_preview_rows[:20],
    }


@router.post("/{project_id}/upload")
async def upload_file(
    project_id: str,
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Validate file extension
    ext = os.path.splitext(file.filename or "")[1].lower()
    if ext not in (".csv", ".xlsx", ".xls"):
        raise HTTPException(status_code=400, detail="Unsupported file type. Please upload CSV or Excel files.")

    contents = await file.read()
    if len(contents) > MAX_FILE_SIZE:
        raise HTTPException(status_code=400, detail="File exceeds 50MB limit.")

    file_id = str(uuid.uuid4())[:8]
    user_folder = f"{current_user.id}-{_safe_folder_name(current_user.first_name)}"
    project_folder = f"{project.id}-{_safe_folder_name(project.name)}"
    safe_filename = _safe_folder_name(os.path.splitext(file.filename or "file")[0]) + ext
    s3_key = f"data/projects/{user_folder}/{project_folder}/{safe_filename}"

    # If a file with the same name already exists, make it unique
    existing_keys = {f["s3_key"] for f in (project.files or [])}
    if s3_key in existing_keys:
        base = _safe_folder_name(os.path.splitext(file.filename or "file")[0])
        safe_filename = f"{base}-{file_id}{ext}"
        s3_key = f"data/projects/{user_folder}/{project_folder}/{safe_filename}"

    # Save locally first for fast access
    local_path = local_path_for_key(s3_key)
    os.makedirs(os.path.dirname(local_path), exist_ok=True)
    with open(local_path, "wb") as fh:
        fh.write(contents)

    # Parse from local file
    try:
        preview = parse_file(local_path, file.filename or "unknown")
    except Exception as e:
        os.unlink(local_path)
        raise HTTPException(status_code=400, detail=f"Failed to parse file: {str(e)}")

    # Upload to S3 in background
    threading.Thread(
        target=_upload_to_s3_background,
        args=(contents, s3_key),
        daemon=True,
    ).start()

    # Append to project files list (JSONB column)
    file_entry = {
        "file_id": file_id,
        "file_name": file.filename,
        "s3_key": s3_key,
        "file_preview": preview,
    }
    current_files = list(project.files or [])
    current_files.append(file_entry)
    project.files = current_files

    # Update combined preview and status
    project.status = "uploaded"
    project.file_name = ", ".join(f["file_name"] for f in project.files)
    project.file_preview = _build_combined_preview(project.files)
    project.analysis_result = None

    db.commit()
    db.refresh(project)

    return {"file_id": file_id, "file_preview": preview, "project": project.to_dict()}


@router.delete("/{project_id}/files/{file_id}")
def remove_file(
    project_id: str,
    file_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    file_entry = next((f for f in (project.files or []) if f["file_id"] == file_id), None)
    if not file_entry:
        raise HTTPException(status_code=404, detail="File not found")

    # Remove local file
    local_path = local_path_for_key(file_entry["s3_key"])
    if os.path.exists(local_path):
        os.unlink(local_path)

    # Remove from S3
    s3 = get_s3_client()
    s3.delete_file(file_entry["s3_key"])

    # Remove from project files
    project.files = [f for f in project.files if f["file_id"] != file_id]

    # Update combined preview
    if project.files:
        project.file_preview = _build_combined_preview(project.files)
        project.file_name = ", ".join(f["file_name"] for f in project.files)
    else:
        project.file_preview = None
        project.file_name = None
        project.status = "created"

    project.analysis_result = None

    db.commit()
    db.refresh(project)

    return {"detail": "File removed", "project": project.to_dict()}
