import re
import logging

from fastapi import APIRouter, HTTPException, Query
from sqlalchemy import text

from database import get_base_db

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/tenant", tags=["tenant"])

# Only allow safe schema names (alphanumeric + underscore)
_SCHEMA_RE = re.compile(r"^[a-zA-Z_][a-zA-Z0-9_]*$")


@router.get("/resolve")
def resolve_tenant(
    tenant_name: str = Query(..., min_length=1, max_length=100),
    schema: str = Query("data", min_length=1, max_length=63),
):
    """
    Look up a tenant by name in the base database.

    Queries {schema}.tenants for the given tenant_name and returns the
    tenant record containing RDS connection details, S3 config, etc.

    This endpoint always queries the BASE database (not tenant-specific),
    and is public (no auth required) because it is called before login.
    """
    # Validate schema name to prevent SQL injection (identifiers can't be parameterized)
    if not _SCHEMA_RE.match(schema):
        raise HTTPException(status_code=400, detail="Invalid schema name")

    db = next(get_base_db())
    try:
        query = text(f'SELECT * FROM "{schema}".tenants WHERE tenant_name = :tenant_name')
        result = db.execute(query, {"tenant_name": tenant_name})
        row = result.mappings().first()

        if not row:
            raise HTTPException(status_code=404, detail="Tenant not found")

        tenant = dict(row)
        logger.info("Resolved tenant: %s (id=%s)", tenant.get("tenant_name"), tenant.get("id", tenant.get("tenant_id")))
        return tenant
    except HTTPException:
        raise
    except Exception as e:
        logger.error("Failed to resolve tenant '%s': %s", tenant_name, str(e))
        raise HTTPException(status_code=500, detail="Failed to resolve tenant")
    finally:
        db.close()
