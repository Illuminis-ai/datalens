"""
In-memory task registry for background analysis jobs.

Tracks running analysis threads by project_id, supports cancellation
via threading.Event, and provides status queries for frontend polling.
"""

import time
import logging
import threading
from typing import Any

logger = logging.getLogger(__name__)

# project_id → task info dict
_tasks: dict[str, dict[str, Any]] = {}
_lock = threading.Lock()


def start_task(project_id: str, target_fn, kwargs: dict, estimated_seconds: float):
    """Launch a background thread for analysis and register it."""
    cancel_event = threading.Event()

    def wrapper():
        try:
            target_fn(cancel_event=cancel_event, **kwargs)
        except Exception as e:
            logger.error("Background analysis failed for %s: %s", project_id, str(e))
            with _lock:
                if project_id in _tasks:
                    _tasks[project_id]["status"] = "failed"
                    _tasks[project_id]["error"] = str(e)

    thread = threading.Thread(target=wrapper, daemon=True)

    with _lock:
        _tasks[project_id] = {
            "thread": thread,
            "cancelled": cancel_event,
            "status": "running",
            "started_at": time.time(),
            "estimated_seconds": estimated_seconds,
            "error": None,
        }

    thread.start()
    logger.info("Started background analysis for project %s (est. %ds)", project_id, int(estimated_seconds))


def cancel_task(project_id: str) -> bool:
    """Signal cancellation for a running task. Returns True if found."""
    with _lock:
        task = _tasks.get(project_id)
        if not task or task["status"] != "running":
            return False
        task["cancelled"].set()
        task["status"] = "cancelled"
    logger.info("Cancelled analysis for project %s", project_id)
    return True


def complete_task(project_id: str, status: str = "complete"):
    """Mark a task as complete (called from background thread)."""
    with _lock:
        task = _tasks.get(project_id)
        if task:
            task["status"] = status


def is_cancelled(project_id: str) -> bool:
    """Check if a task has been cancelled (called from background thread)."""
    with _lock:
        task = _tasks.get(project_id)
        if not task:
            return False
        return task["cancelled"].is_set()


def get_task_status(project_id: str) -> dict | None:
    """Get current status info for a task (for polling endpoint)."""
    with _lock:
        task = _tasks.get(project_id)
        if not task:
            return None
        return {
            "status": task["status"],
            "estimated_seconds": task["estimated_seconds"],
            "elapsed_seconds": round(time.time() - task["started_at"], 1),
            "error": task["error"],
        }


def cleanup_task(project_id: str):
    """Remove a completed/cancelled task from the registry."""
    with _lock:
        _tasks.pop(project_id, None)
