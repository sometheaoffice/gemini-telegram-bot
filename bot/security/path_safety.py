"""
Ensures per-user temp file paths always stay inside temp/{user_id}/
and can never escape that directory — even if a filename is malicious.
"""

import os
import uuid

TEMP_ROOT = "temp"


def get_user_temp_dir(user_id: int) -> str:
    """
    Returns temp/{user_id}/, creating it if needed. user_id is an
    integer straight from Telegram — not user-controllable text —
    so this part alone is already safe from path traversal.
    """
    user_dir = os.path.join(TEMP_ROOT, str(user_id))
    os.makedirs(user_dir, exist_ok=True)
    return user_dir


def build_safe_temp_path(user_id: int, original_filename: str) -> str:
    """
    Builds a safe destination path for a downloaded file. Critically,
    we do NOT use original_filename directly in the path — an attacker
    could name a file "../../../etc/something" to attempt to write
    outside temp/{user_id}/ entirely (a directory traversal attack).

    Instead, we generate our own random filename and keep only the
    file extension from the original name.
    """
    user_dir = get_user_temp_dir(user_id)

    ext = ""
    if "." in original_filename:
        ext = "." + original_filename.rsplit(".", maxsplit=1)[-1].lower()

    safe_filename = f"{uuid.uuid4().hex}{ext}"
    return os.path.join(user_dir, safe_filename)