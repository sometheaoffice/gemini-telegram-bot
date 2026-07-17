"""
Application configuration loader.

Reads environment variables from .env and exposes them as a single,
validated Settings object. No other module should read os.environ
directly — everything goes through this file.
"""

import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Load the .env file's contents into the process's environment variables.
# This must happen before we try to read anything with os.getenv().
load_dotenv()


@dataclass(frozen=True)
class Settings:
    """
    Immutable container for all application configuration values.

    frozen=True means once created, a Settings instance's fields
    cannot be reassigned — this prevents accidental mutation of
    config values anywhere else in the codebase.
    """
    bot_token: str
    gemini_api_key: str
    database_url: str
    session_timeout: int
    max_history: int


def _get_required(key: str) -> str:
    """
    Read a required environment variable.

    Raises a clear error immediately at startup if it's missing,
    rather than letting the bot start and fail confusingly later
    (e.g. deep inside a Telegram handler when it tries to authenticate).
    """
    value = os.getenv(key)
    if not value:
        raise RuntimeError(
            f"Missing required environment variable: {key}. "
            f"Did you create a .env file based on .env.example?"
        )
    return value


def load_settings() -> Settings:
    """
    Build and return the application's Settings object.

    Call this once, near the start of main.py, and pass the result
    down to whatever needs it (dependency injection) rather than
    having every module call load_settings() independently.
    """
    return Settings(
        bot_token=_get_required("BOT_TOKEN"),
        gemini_api_key=_get_required("GEMINI_API_KEY"),
        database_url=os.getenv("DATABASE_URL", "sqlite:///bot_database.db"),
        session_timeout=int(os.getenv("SESSION_TIMEOUT", "1800")),
        max_history=int(os.getenv("MAX_HISTORY", "20")),
    )