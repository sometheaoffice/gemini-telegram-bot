"""
SessionManager: owns the in-memory collection of all active UserSessions,
keyed by Telegram user_id. This is the ONLY place in the codebase that
should directly hold a dict of sessions — everything else asks this
manager for the session it needs.
"""

import asyncio
import logging

from bot.session.user_session import UserSession

logger = logging.getLogger(__name__)


class SessionManager:
    def __init__(self, session_timeout: int):
        self._sessions: dict[int, UserSession] = {}
        self._session_timeout = session_timeout
        # A lock per user_id would be more granular, but a single lock
        # protecting the dict itself is simpler and sufficient here —
        # we'll revisit this specific tradeoff in the Security /
        # Thread-safety section, since it's genuinely worth discussing
        # in depth rather than just asserting it's fine.
        self._lock = asyncio.Lock()

    async def get_or_create(self, user_id: int, chat_id: int) -> UserSession:
        """
        Returns the existing session for this user, or creates a new
        one if none exists yet. This is the ONLY way sessions come
        into existence — never construct UserSession directly elsewhere.
        """
        async with self._lock:
            session = self._sessions.get(user_id)
            if session is None:
                session = UserSession(user_id=user_id, chat_id=chat_id)
                self._sessions[user_id] = session
                logger.info("Created new session for user_id=%s", user_id)
            session.touch()
            return session

    async def remove(self, user_id: int) -> None:
        """Explicitly remove a user's session (e.g. on /reset, if desired)."""
        async with self._lock:
            if user_id in self._sessions:
                del self._sessions[user_id]
                logger.info("Removed session for user_id=%s", user_id)

    async def cleanup_expired(self) -> int:
        """
        Removes all sessions that have been inactive longer than
        session_timeout. Intended to be called periodically by a
        background task (we'll wire this up in main.py later).
        Returns the number of sessions removed.
        """
        async with self._lock:
            expired_ids = [
                uid for uid, session in self._sessions.items()
                if session.is_expired(self._session_timeout)
            ]
            for uid in expired_ids:
                del self._sessions[uid]

        if expired_ids:
            logger.info("Cleaned up %d expired session(s)", len(expired_ids))
        return len(expired_ids)

    def session_count(self) -> int:
        """Number of currently active sessions — useful for monitoring/debugging."""
        return len(self._sessions)