"""
Data access for the user_settings table — a flexible per-user
key-value store, separate from the fixed columns on User.
"""

from sqlalchemy import select
from sqlalchemy.orm import Session
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from bot.database.models import UserSettings


class SettingsRepository:
    def get(self, db: Session, user_id: int, key: str, default: str | None = None) -> str | None:
        stmt = select(UserSettings.setting_value).where(
            UserSettings.user_id == user_id,
            UserSettings.setting_key == key,
        )
        result = db.execute(stmt).scalar_one_or_none()
        return result if result is not None else default

    def set(self, db: Session, user_id: int, key: str, value: str) -> None:
        """
        Insert or update a setting. Uses SQLite's "upsert" (INSERT ...
        ON CONFLICT DO UPDATE) so we don't need a separate "does this
        already exist?" query first — the unique index we created in
        Step 8 (user_id, setting_key) is what makes this possible: it's
        what tells the database which row counts as "the same setting."
        """
        stmt = sqlite_insert(UserSettings).values(
            user_id=user_id, setting_key=key, setting_value=value
        )
        stmt = stmt.on_conflict_do_update(
            index_elements=["user_id", "setting_key"],
            set_={"setting_value": value},
        )
        db.execute(stmt)
        db.commit()

    def get_all(self, db: Session, user_id: int) -> dict[str, str]:
        stmt = select(UserSettings.setting_key, UserSettings.setting_value).where(
            UserSettings.user_id == user_id
        )
        rows = db.execute(stmt).all()
        return {key: value for key, value in rows}