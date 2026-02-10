import os
import logging
import time
import threading

from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from database import get_db
from models.user import User
from models.project import Project
from services.auth_service import get_current_user
from services.ai_analyzer import run_ai_analysis
from services.mock_analyzer import run_mock_analysis
from services import task_manager
from services.email_service import send_analysis_complete_email
from utils.tenant_context import get_current_tenant, set_current_tenant

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/projects", tags=["analysis"])


def _estimate_seconds(files: list) -> float:
    """Estimate analysis time in seconds based on total file size."""
    total_bytes = sum(
        f.get("file_preview", {}).get("file_size_bytes", 0)
        for f in files
    )
    total_mb = total_bytes / (1024 * 1024)
    # Heuristic: base 30s + 15s per MB
    return round(30 + total_mb * 15, 0)


def _run_analysis_background(
    cancel_event: threading.Event,
    project_id: str,
    files: list,
    file_preview: dict | None,
    user_email: str,
    project_name: str,
    tenant_config: dict | None,
    send_email: bool,
):
    """Run analysis in a background thread."""
    # Restore tenant context for this thread
    set_current_tenant(tenant_config)

    db_gen = get_db()
    db = next(db_gen)

    try:
        project = db.query(Project).filter(Project.id == project_id).first()
        if not project:
            logger.error("Background analysis: project %s not found", project_id)
            task_manager.complete_task(project_id, "failed")
            return

        # ── Checkpoint 1: before analysis ──
        if cancel_event.is_set():
            project.status = "uploaded"
            db.commit()
            task_manager.complete_task(project_id, "cancelled")
            logger.info("Analysis cancelled before start: %s", project_id)
            return

        # Run the analysis (timed)
        t_start = time.monotonic()

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if api_key:
            try:
                logger.info("Running AI-powered analysis for project %s (%d files)", project_id, len(files))
                if files:
                    result = run_ai_analysis(project_id, files=files)
                else:
                    result = run_ai_analysis(project_id, file_preview=file_preview)
            except Exception as e:
                logger.error("AI analysis failed, falling back to mock: %s", str(e))
                if files:
                    result = run_mock_analysis(project_id, files=files)
                else:
                    result = run_mock_analysis(project_id, file_preview=file_preview)
        else:
            logger.info("ANTHROPIC_API_KEY not set — using mock analysis for project %s", project_id)
            if files:
                result = run_mock_analysis(project_id, files=files)
            else:
                result = run_mock_analysis(project_id, file_preview=file_preview)

        analysis_duration = round(time.monotonic() - t_start, 2)

        # Compute seconds-per-MB
        total_bytes = sum(
            f.get("file_preview", {}).get("file_size_bytes", 0)
            for f in files
        )
        total_mb = total_bytes / (1024 * 1024)
        seconds_per_mb = round(analysis_duration / total_mb, 2) if total_mb > 0 else None

        # ── Checkpoint 2: after analysis, before saving ──
        if cancel_event.is_set():
            project.status = "uploaded"
            db.commit()
            task_manager.complete_task(project_id, "cancelled")
            logger.info("Analysis cancelled after completion: %s", project_id)
            return

        # Save results
        if result["overall_score"] < 50:
            project.status = "critical"
        else:
            project.status = "complete"

        project.headline = result.get("headline")
        project.summary = result.get("summary")
        project.key_takeaways = result.get("key_takeaways")
        project.recommendations = result.get("recommendations")
        project.anomaly_type_data_table = result.get("anomaly_breakdown")
        project.data_category_quality = result.get("category_scores")
        project.analysis_result = result
        project.analysis_duration_seconds = analysis_duration
        project.analysis_seconds_per_mb = seconds_per_mb

        db.commit()
        task_manager.complete_task(project_id, "complete")
        logger.info("Background analysis complete for project %s", project_id)

        # Send email notification for long-running analyses
        if send_email and user_email:
            send_analysis_complete_email(user_email, project_name, project_id)

    except Exception as e:
        logger.error("Background analysis error for %s: %s", project_id, str(e))
        try:
            project = db.query(Project).filter(Project.id == project_id).first()
            if project:
                project.status = "uploaded"
                db.commit()
        except Exception:
            db.rollback()
        task_manager.complete_task(project_id, "failed")
    finally:
        try:
            next(db_gen)
        except StopIteration:
            pass


@router.post("/{project_id}/analyze")
def analyze_project(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    # Require at least one file uploaded
    if not project.files and not project.file_preview:
        raise HTTPException(status_code=400, detail="No file uploaded. Upload a file before running analysis.")

    # Prevent double-submission
    existing = task_manager.get_task_status(project_id)
    if existing and existing["status"] == "running":
        raise HTTPException(status_code=409, detail="Analysis is already running for this project.")

    # Estimate time and determine whether to send email
    files = list(project.files or [])
    estimated_seconds = _estimate_seconds(files)
    send_email = estimated_seconds > 300  # > 5 minutes

    # Set status to analyzing
    project.status = "analyzing"
    db.commit()

    # Capture tenant context for the background thread
    tenant_config = get_current_tenant()

    # Launch background thread
    task_manager.start_task(
        project_id=project_id,
        target_fn=_run_analysis_background,
        kwargs={
            "project_id": project_id,
            "files": files,
            "file_preview": project.file_preview,
            "user_email": current_user.email,
            "project_name": project.name,
            "tenant_config": tenant_config,
            "send_email": send_email,
        },
        estimated_seconds=estimated_seconds,
    )

    return JSONResponse(
        status_code=202,
        content={
            "message": "Analysis started",
            "estimated_seconds": estimated_seconds,
            "send_email": send_email,
        },
    )


@router.get("/{project_id}/analyze/status")
def get_analysis_status(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Poll endpoint for frontend to check analysis progress."""
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    task_status = task_manager.get_task_status(project_id)

    if task_status:
        return {
            **task_status,
            "project_status": project.status,
        }

    # No active task — return project status directly
    # (handles page reload, server restart, or completed tasks that were cleaned up)
    return {
        "status": "complete" if project.status in ("complete", "critical") else "idle",
        "estimated_seconds": 0,
        "elapsed_seconds": 0,
        "error": None,
        "project_status": project.status,
    }


@router.post("/{project_id}/analyze/cancel")
def cancel_analysis(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Cancel a running analysis job."""
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")

    cancelled = task_manager.cancel_task(project_id)

    if not cancelled:
        # No running task — reset project status if it's stuck on "analyzing"
        if project.status == "analyzing":
            project.status = "uploaded"
            db.commit()

    return {"detail": "Analysis cancelled"}


@router.get("/{project_id}/analysis")
def get_analysis(
    project_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    project = db.query(Project).filter(Project.id == project_id, Project.user_id == current_user.id).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    if not project.analysis_result:
        raise HTTPException(status_code=404, detail="No analysis results found. Run analysis first.")

    return project.analysis_result
