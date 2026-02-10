"""
AWS S3 file storage utility.

Provides upload, download, delete, and presigned URL operations
for storing user avatars and data files in S3.

Tenant-aware: get_s3_client() checks the per-request tenant context
and returns a client configured with the tenant's bucket/prefix.
"""

import os
import logging

import boto3
from botocore.exceptions import ClientError

from utils.tenant_context import get_current_tenant

logger = logging.getLogger(__name__)


class S3Client:
    """Wrapper around boto3 S3 client with bucket/prefix defaults."""

    def __init__(self, bucket: str, root_prefix: str = ""):
        self.bucket = bucket
        self.root_prefix = root_prefix

        from utils import get_boto3_session
        session = get_boto3_session()
        self.client = session.client("s3")
        logger.info("S3 client initialized: bucket=%s, prefix=%s", self.bucket, self.root_prefix)

    def _full_key(self, key: str) -> str:
        """Prepend the root prefix to a relative key."""
        return f"{self.root_prefix}{key}"

    def upload_file(self, file_bytes: bytes, key: str, content_type: str | None = None) -> str:
        """
        Upload file bytes to S3.

        Args:
            file_bytes: Raw file content.
            key: Relative key (root prefix is prepended automatically).
            content_type: Optional MIME type for the object.

        Returns:
            The full S3 key (with prefix).
        """
        full_key = self._full_key(key)
        extra_args = {}
        if content_type:
            extra_args["ContentType"] = content_type

        self.client.put_object(
            Bucket=self.bucket,
            Key=full_key,
            Body=file_bytes,
            **extra_args,
        )
        logger.info("Uploaded s3://%s/%s (%d bytes)", self.bucket, full_key, len(file_bytes))
        return full_key

    def download_file(self, key: str) -> bytes:
        """Download a file from S3 and return its bytes."""
        full_key = self._full_key(key)
        response = self.client.get_object(Bucket=self.bucket, Key=full_key)
        data = response["Body"].read()
        logger.debug("Downloaded s3://%s/%s (%d bytes)", self.bucket, full_key, len(data))
        return data

    def delete_file(self, key: str):
        """Delete a file from S3."""
        full_key = self._full_key(key)
        self.client.delete_object(Bucket=self.bucket, Key=full_key)
        logger.info("Deleted s3://%s/%s", self.bucket, full_key)

    def generate_presigned_url(self, key: str, expiration: int = 3600) -> str:
        """Generate a presigned GET URL for a file (default 1 hour expiry)."""
        full_key = self._full_key(key)
        url = self.client.generate_presigned_url(
            "get_object",
            Params={"Bucket": self.bucket, "Key": full_key},
            ExpiresIn=expiration,
        )
        return url

    def copy_file(self, old_key: str, new_key: str):
        """Copy an object within the same bucket."""
        full_old = self._full_key(old_key)
        full_new = self._full_key(new_key)
        self.client.copy_object(
            Bucket=self.bucket,
            CopySource={"Bucket": self.bucket, "Key": full_old},
            Key=full_new,
        )
        logger.info("Copied s3://%s/%s -> %s", self.bucket, full_old, full_new)

    def file_exists(self, key: str) -> bool:
        """Check if a file exists in S3."""
        full_key = self._full_key(key)
        try:
            self.client.head_object(Bucket=self.bucket, Key=full_key)
            return True
        except ClientError:
            return False


# ── Cached clients keyed by (bucket, prefix) ──────────────────────
_s3_clients: dict[tuple[str, str], S3Client] = {}


def get_s3_client() -> S3Client:
    """
    Get an S3 client for the current tenant.

    If a tenant is active (set by middleware), returns a client configured
    with the tenant's s3_bucket and s3_root_prefix. Otherwise falls back
    to the default bucket/prefix from environment variables.
    """
    tenant = get_current_tenant()

    if tenant and tenant.get("s3_bucket"):
        bucket = tenant["s3_bucket"]
        prefix = tenant.get("s3_root_prefix", "")
    else:
        bucket = os.getenv("S3_BUCKET")
        prefix = os.getenv("S3_ROOTE_PREFIX", "")

    if not bucket:
        raise RuntimeError("No S3 bucket configured (env S3_BUCKET or tenant s3_bucket)")

    cache_key = (bucket, prefix)
    if cache_key not in _s3_clients:
        _s3_clients[cache_key] = S3Client(bucket, prefix)

    return _s3_clients[cache_key]
