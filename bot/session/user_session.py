"""
UserSession: everything about a single user's current, transient
interaction with the bot. One instance exists per active user,
held in memory by SessionManager (next).
"""

from dataclasses import dataclass, field
from datetime import datetime, timezone
from typing import Any

from bot.session.workflow_state import WorkflowState


@dataclass
class UserSession:
    user_id: int
    chat_id: int

    language: str = "en"
    workflow_state: WorkflowState = WorkflowState.IDLE

    # Files currently associated with an in-progress operation for this
    # user only (e.g. a downloaded audio file awaiting processing).
    # Cleared once that operation completes — see the Audio section later.
    temporary_files: list[str] = field(default_factory=list)

    # Free-form per-user settings not important enough to need a DB
    # round-trip on every read (e.g. a UI preference toggled mid-session).
    settings: dict[str, Any] = field(default_factory=dict)

    # Holds context for a multi-step operation in progress — e.g. which
    # command initiated a WAITING_CONFIRMATION state, so the handler
    # that processes the user's "yes"/"no" knows what it's confirming.
    pending_operation: dict[str, Any] | None = None

    last_activity: datetime = field(
        default_factory=lambda: datetime.now(timezone.utc)
    )

    def touch(self) -> None:
        """Update last_activity to now — called on every incoming message."""
        self.last_activity = datetime.now(timezone.utc)

    def is_expired(self, timeout_seconds: int) -> bool:
        """
        True if this session has been inactive longer than timeout_seconds.
        Used by SessionManager to clean up stale sessions periodically.
        """
        elapsed = (datetime.now(timezone.utc) - self.last_activity).total_seconds()
        return elapsed > timeout_seconds