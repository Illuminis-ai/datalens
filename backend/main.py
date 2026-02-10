import os
import logging

from dotenv import load_dotenv

# Load .env BEFORE any imports that trigger database/engine creation
load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.base import BaseHTTPMiddleware
from sqlalchemy import text

from routers import projects, uploads, analysis
from routers import auth, users, settings, tenant
from database import init_db, get_base_db
from utils.tenant_context import (
    set_current_tenant,
    get_cached_tenant,
    cache_tenant,
)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")

logger = logging.getLogger(__name__)
logger.info("ANTHROPIC_API_KEY %s", "is set" if os.getenv("ANTHROPIC_API_KEY") else "is NOT set (will use mock analyzer)")

# ── Paths that should skip tenant resolution ───────────────────────
_SKIP_TENANT_PATHS = {"/", "/api/tenant/resolve", "/docs", "/openapi.json", "/redoc"}


class TenantMiddleware(BaseHTTPMiddleware):
    """
    Reads the X-Tenant-ID header from every request, resolves the tenant
    config from the base database (with caching), and sets it in the
    per-request context variable so get_db() and get_s3_client() route
    to the correct tenant resources.
    """

    async def dispatch(self, request: Request, call_next):
        # Skip tenant resolution for non-tenant-specific paths
        if request.url.path in _SKIP_TENANT_PATHS:
            set_current_tenant(None)
            return await call_next(request)

        tenant_id = request.headers.get("x-tenant-id")

        if not tenant_id:
            # No tenant header → use base/default database
            set_current_tenant(None)
            return await call_next(request)

        # Check cache first
        tenant_config = get_cached_tenant(tenant_id)

        if not tenant_config:
            # Query base database for tenant record
            db = next(get_base_db())
            try:
                query = text('SELECT * FROM "data".tenants WHERE tenant_id = :tid')
                result = db.execute(query, {"tid": tenant_id})
                row = result.mappings().first()
                if row:
                    tenant_config = dict(row)
                    cache_tenant(tenant_id, tenant_config)
                    logger.info("Tenant resolved via DB: %s", tenant_id)
                else:
                    logger.warning("Tenant ID '%s' not found in data.tenants", tenant_id)
            except Exception as e:
                logger.error("Failed to resolve tenant '%s': %s", tenant_id, str(e))
            finally:
                db.close()

        set_current_tenant(tenant_config)
        response = await call_next(request)
        return response


app = FastAPI(title="DataLens API", version="0.1.0")

# Tenant middleware must be added BEFORE CORS so context is set for all handlers
app.add_middleware(TenantMiddleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Tenant resolution (public, no auth)
app.include_router(tenant.router)

# Auth & user management
app.include_router(auth.router)
app.include_router(users.router)
app.include_router(settings.router)

# Existing routes
app.include_router(projects.router)
app.include_router(uploads.router)
app.include_router(analysis.router)

# Initialize database and seed admin
init_db()


@app.get("/")
def root():
    return {"message": "DataLens API v0.1.0"}
