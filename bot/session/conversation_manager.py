"""
ConversationManager: the single source of truth for reading and writing
a user's conversation history. Every method requires an explicit user_id
— there is no shared/global state here, by design, to guarantee session
isolation between users.
"""

import logging
from sqlalchemy import select, delete
from sqlalchemy.orm import Session

from bot.database.models import ConversationHistory

logger = logging.getLogger(__name__)


class ConversationManager:
    """
    Wraps read/write access to the conversation_history table.

    max_history: the maximum number of turns (user+model messages combined)
    kept per user. Enforced by trim(), not automatically on every append —
    callers decide when trimming happens (we'll call it right after append
    in the service layer, coming in a later step).
    """

    def __init__(self, max_history: int):
        self._max_history = max_history

    def append(self, db: Session, user_id: int, role: str, content: str) -> None:
        """
        Add a single turn to a user's history.

        role must be "user" or "model" — matching exactly what the
        Gemini client (Step 11) expects, so load() can hand its output
        straight to generate_reply() with no translation needed.
        """
        if role not in ("user", "model"):
            raise ValueError(f"Invalid role: {role!r}. Must be 'user' or 'model'.")

        entry = ConversationHistory(user_id=user_id, role=role, content=content)
        db.add(entry)
        db.commit()
        logger.debug("Appended %s message for user_id=%s", role, user_id)

    def load(self, db: Session, user_id: int) -> list[dict[str, str]]:
        """
        Load a user's conversation history, oldest first, in the exact
        shape the Gemini client's generate_reply() expects.

        Only ever queries rows matching this specific user_id — this
        WHERE clause is what actually enforces isolation at the data
        access layer, not just at the API layer above it.
        """
        stmt = (
            select(ConversationHistory)
            .where(ConversationHistory.user_id == user_id)
            .order_by(ConversationHistory.timestamp.asc())
        )
        rows = db.execute(stmt).scalars().all()
        return [{"role": row.role, "content": row.content} for row in rows]

    def trim(self, db: Session, user_id: int) -> None:
        """
        Keep only the most recent max_history turns for this user,
        deleting anything older. Call this after append() to keep
        the table (and future Gemini requests) bounded.
        """
        stmt = (
            select(ConversationHistory.id)
            .where(ConversationHistory.user_id == user_id)
            .order_by(ConversationHistory.timestamp.desc())
            .offset(self._max_history)
        )
        stale_ids = db.execute(stmt).scalars().all()

        if not stale_ids:
            return  # nothing to trim yet

        db.execute(
            delete(ConversationHistory).where(ConversationHistory.id.in_(stale_ids))
        )
        db.commit()
        logger.debug(
            "Trimmed %d old messages for user_id=%s (keeping most recent %d)",
            len(stale_ids), user_id, self._max_history,
        )

    def clear(self, db: Session, user_id: int) -> None:
        """
        Wipe a user's entire history — used by the /reset command.
        """
        db.execute(
            delete(ConversationHistory).where(ConversationHistory.user_id == user_id)
        )
        db.commit()
        logger.info("Cleared conversation history for user_id=%s", user_id)

    def save(self, db: Session, user_id: int, user_message: str, model_reply: str) -> None:
        """
        Convenience method: append both sides of one exchange, then trim.
        This is what handlers will actually call most of the time —
        append() and trim() individually exist for finer control and
        for testing.
        """
        self.append(db, user_id, "user", user_message)
        self.append(db, user_id, "model", model_reply)
        self.trim(db, user_id)