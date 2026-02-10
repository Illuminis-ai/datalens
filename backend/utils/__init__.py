import os
import logging

import boto3

logger = logging.getLogger(__name__)


def get_boto3_session(region: str | None = None) -> boto3.Session:
    """
    Create a boto3 session using the named profile in development,
    or default credentials (IAM instance role) in production.
    """
    env = os.getenv("ENVIRONMENT", "production")
    rgn = region or os.getenv("AWS_REGION", "us-west-2")

    if env == "development":
        profile = os.getenv("AWS_PROFILE", "illuminis")
        logger.info("boto3 session (dev): profile=%s, region=%s", profile, rgn)
        return boto3.Session(profile_name=profile, region_name=rgn)
    else:
        logger.info("boto3 session (prod): using default credentials, region=%s", rgn)
        return boto3.Session(region_name=rgn)
