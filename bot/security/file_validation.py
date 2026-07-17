"""
Validation for user-uploaded files before we act on them at all.
"""

ALLOWED_AUDIO_EXTENSIONS = {".ogg", ".mp3", ".wav", ".m4a"}
MAX_AUDIO_SIZE_BYTES = 20 * 1024 * 1024  # 20 MB


class FileValidationError(Exception):
    """Raised when an uploaded file fails validation."""


def validate_audio_extension(filename: str) -> None:
    ext = "." + filename.rsplit(".", maxsplit=1)[-1].lower() if "." in filename else ""
    if ext not in ALLOWED_AUDIO_EXTENSIONS:
        raise FileValidationError(
            f"Unsupported audio format '{ext}'. Allowed: {', '.join(ALLOWED_AUDIO_EXTENSIONS)}"
        )


def validate_audio_size(size_bytes: int) -> None:
    if size_bytes > MAX_AUDIO_SIZE_BYTES:
        raise FileValidationError(
            f"Audio file too large ({size_bytes / 1_048_576:.1f} MB). "
            f"Max allowed: {MAX_AUDIO_SIZE_BYTES / 1_048_576:.0f} MB."
        )