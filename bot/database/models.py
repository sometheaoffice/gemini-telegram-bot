"""
SQLAlchemy ORM models — the Python representation of our database tables.

Each class below becomes a real SQL table when we run our table-creation
step. Instances of these classes are individual rows.
"""

from datetime import datetime, timezone
from sqlalchemy import (
    String, Integer, BigInteger, Text, DateTime, ForeignKey, Index
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    """
    Every model inherits from this. SQLAlchemy uses it to collect
    all table definitions together (so we can create them all at once).
    """
    pass


class User(Base):
    __tablename__ = "users"

    # Telegram's own user ID — we use it directly as our primary key
    # rather than inventing our own auto-increment ID, since it's
    # already globally unique and it's the value we'll look users up by
    # on every single incoming message.
    user_id: Mapped[int] = mapped_column(BigInteger, primary_key=True)

    chat_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    username: Mapped[str | None] = mapped_column(String(255), nullable=True)
    first_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    language: Mapped[str] = mapped_column(String(10), default="en")

    created_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    last_activity: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    # relationship() doesn't create a column — it tells SQLAlchemy how
    # to fetch related rows from other tables (Python-side convenience).
    conversation_history: Mapped[list["ConversationHistory"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )


class ConversationHistory(Base):
    __tablename__ = "conversation_history"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)

    # Foreign key: links this row to a specific user. If that user's
    # row is deleted, cascade="all, delete-orphan" above means their
    # history rows get deleted too — no orphaned data left behind.
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.user_id"))

    role: Mapped[str] = mapped_column(String(20))  # "user" or "model"
    content: Mapped[str] = mapped_column(Text)
    timestamp: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )

    user: Mapped["User"] = relationship(back_populates="conversation_history")

    # An index speeds up the most common query we'll run on this table:
    # "get all history rows for user X, ordered by time." Without it,
    # SQLite would scan every row in the table on every lookup.
    __table_args__ = (
        Index("ix_conversation_user_time", "user_id", "timestamp"),
    )


class UserSettings(Base):
    __tablename__ = "user_settings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.user_id"))
    setting_key: Mapped[str] = mapped_column(String(100))
    setting_value: Mapped[str] = mapped_column(Text)

    __table_args__ = (
        # A user shouldn't have the same setting key twice — this
        # constraint enforces that at the database level, not just
        # in our application code (defense in depth).
        Index("ix_user_setting_unique", "user_id", "setting_key", unique=True),
    )


class UploadedFile(Base):
    __tablename__ = "uploaded_files"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.user_id"))
    file_name: Mapped[str] = mapped_column(String(255))
    file_path: Mapped[str] = mapped_column(String(500))
    file_type: Mapped[str] = mapped_column(String(50))
    uploaded_at: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )
    processed: Mapped[bool] = mapped_column(default=False)


class RequestLog(Base):
    __tablename__ = "request_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("users.user_id"))
    request_type: Mapped[str] = mapped_column(String(50))
    status: Mapped[str] = mapped_column(String(20))  # "success", "error", "rate_limited"
    timestamp: Mapped[datetime] = mapped_column(
        DateTime, default=lambda: datetime.now(timezone.utc)
    )