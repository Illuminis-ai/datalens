"""
Local file storage utility.

Provides a consistent local cache directory alongside the backend,
so uploaded files can be served quickly without hitting S3.
"""

import os

# Local file cache directory (backend/../uploads or backend/uploads)
UPLOAD_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "uploads")


def local_path_for_key(s3_key: str) -> str:
    """Return the local filesystem path for a given S3 key."""
    return os.path.join(UPLOAD_DIR, s3_key)
