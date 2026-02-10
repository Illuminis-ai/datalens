#!/usr/bin/env python3
"""
Database migration / bootstrap script for DataLens.

Run this ONCE to set up the RDS PostgreSQL database from scratch:
  1. Creates the database (e.g. base-tenant-datalens) if it doesn't exist
  2. Creates the "data" schema for tenant lookups
  3. Creates the data.tenants table
  4. Creates the application tables (users, app_settings) via SQLAlchemy
  5. Seeds the default admin user and app settings

Usage:
  cd datalens/backend
  source env/bin/activate
  python migrate.py
"""

import os
import sys
import logging

from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(os.path.dirname(__file__)), ".env"))

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

from utils.aws_db import _create_rds_connection, download_rds_ca_bundle


def get_env():
    host = os.getenv("DB_HOST")
    port = int(os.getenv("DB_PORT", "5432"))
    user = os.getenv("DB_USER")
    dbname = os.getenv("DEEFAULT_DB_NAME")
    region = os.getenv("AWS_REGION", "us-west-2")
    profile = os.getenv("AWS_PROFILE")

    if not all([host, user, dbname]):
        logger.error("Missing env vars. Set DB_HOST, DB_USER, DEEFAULT_DB_NAME in .env")
        sys.exit(1)

    return host, port, user, dbname, region, profile


def step1_create_database():
    """Connect to the default 'postgres' database and create the target DB."""
    host, port, user, dbname, region, profile = get_env()

    logger.info("Step 1: Creating database '%s' (if not exists)...", dbname)
    conn = _create_rds_connection(host, port, user, "postgres", region, profile)
    conn.autocommit = True  # CREATE DATABASE can't run inside a transaction
    cur = conn.cursor()

    cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
    if cur.fetchone():
        logger.info("  Database '%s' already exists — skipping.", dbname)
    else:
        # Use quoted identifier for the database name
        cur.execute(f'CREATE DATABASE "{dbname}"')
        logger.info("  Database '%s' created.", dbname)

    cur.close()
    conn.close()


def step2_create_schema_and_tenants_table():
    """Connect to the target DB and create the 'data' schema + tenants table."""
    host, port, user, dbname, region, profile = get_env()

    logger.info("Step 2: Creating 'data' schema and 'tenants' table...")
    conn = _create_rds_connection(host, port, user, dbname, region, profile)
    conn.autocommit = True
    cur = conn.cursor()

    cur.execute("CREATE SCHEMA IF NOT EXISTS data")
    logger.info("  Schema 'data' ready.")

    cur.execute("""
        CREATE TABLE IF NOT EXISTS data.tenants (
            id              SERIAL PRIMARY KEY,
            tenant_id       VARCHAR(100) UNIQUE NOT NULL,
            tenant_name     VARCHAR(100) UNIQUE NOT NULL,
            display_name    VARCHAR(255),
            db_host         VARCHAR(255) NOT NULL,
            db_port         INTEGER NOT NULL DEFAULT 5432,
            db_user         VARCHAR(100) NOT NULL,
            db_name         VARCHAR(100) NOT NULL,
            s3_bucket       VARCHAR(255) NOT NULL,
            s3_root_prefix  VARCHAR(255) NOT NULL DEFAULT '',
            aws_region      VARCHAR(50) NOT NULL DEFAULT 'us-west-2',
            is_active       BOOLEAN NOT NULL DEFAULT TRUE,
            created_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
            updated_at      TIMESTAMP WITH TIME ZONE DEFAULT NOW()
        )
    """)
    logger.info("  Table 'data.tenants' ready.")

    cur.close()
    conn.close()


def step3_create_app_tables():
    """Use SQLAlchemy to create the application tables in the 'data' schema."""
    logger.info("Step 3: Creating application tables via SQLAlchemy (schema=data)...")

    from database import base_engine, Base
    from models.user import User  # noqa: F401
    from models.settings import AppSettings  # noqa: F401
    from models.project import Project  # noqa: F401

    Base.metadata.create_all(bind=base_engine)
    logger.info("  Application tables created / verified (users, app_settings, projects).")


def step4_seed_data():
    """Seed the default admin user and app settings."""
    logger.info("Step 4: Seeding default data...")

    from database import BaseSessionLocal as SessionLocal
    from models.user import User
    from models.settings import AppSettings
    from services.auth_service import hash_password

    db = SessionLocal()
    try:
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
            logger.info("  Seeded default admin: admin@illuminis.ai / Admin123!")
        else:
            logger.info("  Users already exist — skipping admin seed.")

        if db.query(AppSettings).count() == 0:
            db.add(AppSettings())
            db.commit()
            logger.info("  Seeded default app settings.")
        else:
            logger.info("  App settings already exist — skipping.")
    finally:
        db.close()


def main():
    logger.info("=" * 60)
    logger.info("DataLens Database Migration")
    logger.info("=" * 60)

    host, port, user, dbname, region, profile = get_env()
    logger.info("RDS Host:    %s", host)
    logger.info("Database:    %s", dbname)
    logger.info("User:        %s", user)
    logger.info("Region:      %s", region)
    logger.info("AWS Profile: %s", profile)
    logger.info("")

    # Download SSL cert first
    download_rds_ca_bundle()

    step1_create_database()
    step2_create_schema_and_tenants_table()
    step3_create_app_tables()
    step4_seed_data()

    logger.info("")
    logger.info("=" * 60)
    logger.info("Migration complete! You can now start the backend:")
    logger.info("  uvicorn main:app --reload")
    logger.info("=" * 60)


if __name__ == "__main__":
    main()
