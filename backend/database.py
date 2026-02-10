import os
import logging

from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker, declarative_base

from utils.aws_db import create_rds_engine, get_tenant_engine
from utils.tenant_context import get_current_tenant

logger = logging.getLogger(__name__)

# ── Base (default) engine — used for tenant lookups & init ─────────
base_engine = create_rds_engine()
BaseSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=base_engine)
Base = declarative_base()

# All application tables live in the "data" schema
Base.metadata.schema = "data"


def get_base_db():
    """Yield a session bound to the BASE database (for tenant resolution)."""
    db = BaseSessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_db():
    """
    Yield a database session for the CURRENT TENANT.

    Reads the tenant config from the per-request context variable
    (set by TenantMiddleware). If a tenant is active, returns a session
    bound to the tenant-specific RDS endpoint + database. Otherwise
    falls back to the base database.
    """
    tenant = get_current_tenant()

    if tenant and tenant.get("rds_endpoint") and tenant.get("database_name"):
        engine = get_tenant_engine(tenant["rds_endpoint"], tenant["database_name"])
        TenantSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
        db = TenantSession()
    else:
        db = BaseSessionLocal()

    try:
        yield db
    finally:
        db.close()


def init_db():
    from models.user import User  # noqa: F401
    from models.settings import AppSettings  # noqa: F401
    from models.project import Project  # noqa: F401
    from services.auth_service import hash_password

    # Ensure the "data" schema exists before creating tables
    with base_engine.connect() as conn:
        conn.execute(text("CREATE SCHEMA IF NOT EXISTS data"))
        conn.commit()

    Base.metadata.create_all(bind=base_engine)
    logger.info("Database tables created / verified in 'data' schema")

    db = BaseSessionLocal()
    try:
        # Seed admin user if no users exist
        if db.query(User).count() == 0:
            admin = User(
                email="admin@illuminis.ai",
                first_name="Admin",
                last_name="User",
                company="Illuminis",
                hashed_password=hash_password("Admin123!"),
                role="admin",
                is_active=True,
            )
            db.add(admin)
            db.commit()
            logger.info("Seeded default admin user: admin@illuminis.ai / Admin123!")

        # Seed default settings if none exist
        if db.query(AppSettings).count() == 0:
            settings = AppSettings()
            db.add(settings)
            db.commit()
            logger.info("Seeded default app settings")
    finally:
        db.close()
