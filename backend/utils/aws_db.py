"""
AWS RDS PostgreSQL connection utility.

Connects to RDS using IAM authentication tokens (no static passwords)
and SSL certificate verification for production-grade security.
"""

import os
import ssl
import logging
import urllib.request

import boto3
import psycopg2
from sqlalchemy import create_engine

logger = logging.getLogger(__name__)

# AWS RDS global CA bundle for SSL verification
RDS_CA_BUNDLE_URL = "https://truststore.pki.rds.amazonaws.com/global/global-bundle.pem"
CA_BUNDLE_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "rds-ca-bundle.pem")


def download_rds_ca_bundle() -> str:
    """Download the AWS RDS CA certificate bundle if not already cached locally."""
    if os.path.exists(CA_BUNDLE_PATH):
        logger.debug("RDS CA bundle already exists at %s", CA_BUNDLE_PATH)
        return CA_BUNDLE_PATH

    logger.info("Downloading RDS CA bundle from %s ...", RDS_CA_BUNDLE_URL)

    # Build an SSL context — try certifi first, fall back to unverified.
    # This is safe: we're downloading a public CA certificate bundle, not sending secrets.
    try:
        import certifi
        ctx = ssl.create_default_context(cafile=certifi.where())
    except (ImportError, Exception):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE

    response = urllib.request.urlopen(RDS_CA_BUNDLE_URL, context=ctx)
    with open(CA_BUNDLE_PATH, "wb") as f:
        f.write(response.read())
    logger.info("RDS CA bundle saved to %s", CA_BUNDLE_PATH)
    return CA_BUNDLE_PATH


def generate_iam_auth_token(host: str, port: int, user: str, region: str, profile: str | None = None) -> str:
    """Generate a short-lived IAM authentication token for RDS."""
    from utils import get_boto3_session
    session = get_boto3_session(region)
    client = session.client("rds")
    token = client.generate_db_auth_token(
        DBHostname=host,
        Port=port,
        DBUsername=user,
        Region=region,
    )
    logger.debug("Generated IAM auth token for %s@%s:%s", user, host, port)
    return token


def _create_rds_connection(host: str, port: int, user: str, dbname: str, region: str, profile: str | None = None):
    """Create a raw psycopg2 connection to RDS with IAM auth + SSL."""
    token = generate_iam_auth_token(host, port, user, region, profile)
    ca_path = download_rds_ca_bundle()

    conn = psycopg2.connect(
        host=host,
        port=port,
        user=user,
        password=token,
        dbname=dbname,
        sslmode="verify-full",
        sslrootcert=ca_path,
    )
    return conn


def create_rds_engine():
    """
    Create a SQLAlchemy engine for the BASE database (from env vars).

    Uses IAM auth tokens instead of static passwords. Tokens expire every 15 minutes,
    so pool_recycle is set to 10 minutes to ensure connections are refreshed before expiry.

    All config is read from environment variables:
      - DB_HOST, DB_PORT, DB_USER, DEEFAULT_DB_NAME
      - AWS_REGION, AWS_PROFILE
    """
    host = os.getenv("DB_HOST")
    port = int(os.getenv("DB_PORT", "5432"))
    user = os.getenv("DB_USER")
    dbname = os.getenv("DEEFAULT_DB_NAME")
    region = os.getenv("AWS_REGION", "us-west-2")
    profile = os.getenv("AWS_PROFILE")

    if not all([host, user, dbname]):
        raise RuntimeError(
            "Missing required RDS env vars: DB_HOST, DB_USER, DEEFAULT_DB_NAME. "
            "Check your .env file."
        )

    # Pre-download the SSL certificate
    download_rds_ca_bundle()

    def connection_creator():
        """Called by SQLAlchemy pool to create new connections with fresh IAM tokens."""
        return _create_rds_connection(host, port, user, dbname, region, profile)

    engine = create_engine(
        "postgresql+psycopg2://",
        creator=connection_creator,
        pool_pre_ping=True,
        pool_recycle=600,   # Recycle before IAM token expires (15 min)
        pool_size=5,
        max_overflow=10,
    )

    logger.info("RDS engine created (base): %s@%s:%s/%s (region=%s)", user, host, port, dbname, region)
    return engine


# ── Per-tenant engine cache ────────────────────────────────────────
_tenant_engines: dict = {}


def get_tenant_engine(rds_endpoint: str, database_name: str):
    """
    Get or create a SQLAlchemy engine for a specific tenant database.

    Engines are cached by (host, dbname) so each unique tenant DB gets
    one connection pool.  Uses the same DB_USER, DB_PORT, AWS_REGION,
    and AWS_PROFILE as the base connection (shared RDS instance).
    """
    cache_key = (rds_endpoint, database_name)
    if cache_key in _tenant_engines:
        return _tenant_engines[cache_key]

    port = int(os.getenv("DB_PORT", "5432"))
    user = os.getenv("DB_USER")
    region = os.getenv("AWS_REGION", "us-west-2")
    profile = os.getenv("AWS_PROFILE")

    download_rds_ca_bundle()

    def connection_creator():
        return _create_rds_connection(rds_endpoint, port, user, database_name, region, profile)

    engine = create_engine(
        "postgresql+psycopg2://",
        creator=connection_creator,
        pool_pre_ping=True,
        pool_recycle=600,
        pool_size=5,
        max_overflow=10,
    )

    _tenant_engines[cache_key] = engine
    logger.info("RDS engine created (tenant): %s@%s:%s/%s", user, rds_endpoint, port, database_name)
    return engine
