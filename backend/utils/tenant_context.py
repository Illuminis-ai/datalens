"""
Per-request tenant context using Python contextvars.

The tenant middleware sets the current tenant config for each request.
Database and S3 utilities read from this context to route operations
to the correct tenant-specific resources.
"""

import time
import logging
import threading
import contextvars
from typing import Optional

logger = logging.getLogger(__name__)

# ── Context variable (set per-request by middleware) ────────────────
_current_tenant: contextvars.ContextVar[Optional[dict]] = contextvars.ContextVar(
    "current_tenant", default=None
)


def set_current_tenant(tenant_config: dict | None):
    """Set the tenant config for the current request context."""
    _current_tenant.set(tenant_config)


def get_current_tenant() -> dict | None:
    """Get the tenant config for the current request context."""
    return _current_tenant.get()


# ── In-memory tenant cache (shared across requests) ────────────────
_tenant_cache: dict[str, tuple[dict, float]] = {}
_cache_lock = threading.Lock()
CACHE_TTL_SECONDS = 300  # 5 minutes


def get_cached_tenant(tenant_id: str) -> dict | None:
    """Return cached tenant config if still valid, else None."""
    with _cache_lock:
        entry = _tenant_cache.get(tenant_id)
        if entry is None:
            return None
        config, cached_at = entry
        if time.time() - cached_at > CACHE_TTL_SECONDS:
            del _tenant_cache[tenant_id]
            return None
        return config


def cache_tenant(tenant_id: str, config: dict):
    """Store a tenant config in the cache."""
    with _cache_lock:
        _tenant_cache[tenant_id] = (config, time.time())
    logger.debug("Cached tenant config for '%s'", tenant_id)
