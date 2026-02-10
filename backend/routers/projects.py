import os
import re
import shutil
import logging
import threading

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from database import get_db
from models.schemas import ProjectCreate, ProjectUpdate
from models.user import User
from models.project import Project
from services.auth_service import get_current_user
from utils.aws_s3 import get_s3_client
from utils.local_storage import local_path_for_key

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/projects", tags=["projects"])


def _safe_folder_name(name: str) -> str:
    """Sanitize a name for use in S3 key paths."""
    name = name.strip().lower()
    name = re.sub(r"[^a-z0-9_\-]+", "-", name)
    name = re.sub(r"-+", "-", name).strip("-")
    return name or "unnamed"


def _get_project_or_404(project_id: str, user_id: str, db: Session) -> Project:
    """Fetch a project owned by the given user, or raise 404."""
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == user_id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.get("")
def list_projects(current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    projects = db.query(Project).filter(Project.user_id == current_user.id).order_by(Project.created_at.desc()).all()
    return [p.to_dict() for p in projects]


@router.post("", status_code=201)
def create_project(body: ProjectCreate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = Project(
        name=body.name,
        user_id=current_user.id,
    )
    db.add(project)
    db.commit()
    db.refresh(project)
    return project.to_dict()


@router.get("/{project_id}")
def get_project(project_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = _get_project_or_404(project_id, current_user.id, db)
    return project.to_dict()


def _move_files_in_s3_background(files: list, old_project_folder: str, new_project_folder: str):
    """Copy files to new S3 keys and delete old ones (background thread)."""
    try:
        s3 = get_s3_client()
        for f in files:
            old_key = f["old_key"]
            new_key = f["new_key"]
            s3.copy_file(old_key, new_key)
            s3.delete_file(old_key)
        logger.info("S3 rename complete: %s -> %s (%d files)", old_project_folder, new_project_folder, len(files))
    except Exception:
        logger.exception("S3 rename failed: %s -> %s", old_project_folder, new_project_folder)


@router.put("/{project_id}")
def update_project(project_id: str, body: ProjectUpdate, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = _get_project_or_404(project_id, current_user.id, db)
    if body.name is not None:
        name = body.name.strip()
        if not name:
            raise HTTPException(status_code=400, detail="Project name is required")

        old_name = project.name
        project.name = name

        # If there are files and the name actually changed, move them in S3
        if project.files and name != old_name:
            user_folder = f"{current_user.id}-{_safe_folder_name(current_user.first_name)}"
            old_project_folder = f"{project.id}-{_safe_folder_name(old_name)}"
            new_project_folder = f"{project.id}-{_safe_folder_name(name)}"

            move_list = []
            updated_files = []
            for f in project.files:
                old_key = f["s3_key"]
                filename = old_key.rsplit("/", 1)[-1]
                new_key = f"data/projects/{user_folder}/{new_project_folder}/{filename}"
                move_list.append({"old_key": old_key, "new_key": new_key})

                # Move local cached file
                old_local = local_path_for_key(old_key)
                new_local = local_path_for_key(new_key)
                if os.path.exists(old_local):
                    os.makedirs(os.path.dirname(new_local), exist_ok=True)
                    os.rename(old_local, new_local)

                updated_files.append({**f, "s3_key": new_key})

            project.files = updated_files

            # Clean up empty old local directory
            old_local_dir = os.path.dirname(local_path_for_key(move_list[0]["old_key"]))
            if os.path.isdir(old_local_dir) and not os.listdir(old_local_dir):
                os.rmdir(old_local_dir)

            # Move files in S3 in background
            threading.Thread(
                target=_move_files_in_s3_background,
                args=(move_list, old_project_folder, new_project_folder),
                daemon=True,
            ).start()

    db.commit()
    db.refresh(project)
    return project.to_dict()


@router.delete("/{project_id}")
def delete_project(project_id: str, current_user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    project = _get_project_or_404(project_id, current_user.id, db)

    # Delete files from S3 and local cache
    files = list(project.files or [])
    if files:
        s3 = get_s3_client()
        for f in files:
            # Delete local
            local_path = local_path_for_key(f["s3_key"])
            if os.path.exists(local_path):
                os.unlink(local_path)
            # Delete from S3
            try:
                s3.delete_file(f["s3_key"])
            except Exception:
                logger.warning("Failed to delete S3 file: %s", f["s3_key"])

        # Clean up local project directory
        first_local = local_path_for_key(files[0]["s3_key"])
        project_dir = os.path.dirname(first_local)
        if os.path.isdir(project_dir):
            shutil.rmtree(project_dir, ignore_errors=True)

    db.delete(project)
    db.commit()
    return {"detail": "Project deleted"}
