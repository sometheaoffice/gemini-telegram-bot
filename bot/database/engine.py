"""
Database engine setup: creates the SQLAlchemy engine and provides
a function to create all tables if they don't already exist.
"""

from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from bot.database.models import Base


def get_engine(database_url: str):
    """
    Create the SQLAlchemy engine — the object that manages the actual
    connection(s) to the SQLite file.
    """
    # check_same_thread=False is required for SQLite when it will be
    # accessed from multiple async tasks (our bot handles many users
    # concurrently). We'll pair this with careful session handling
    # later in the Security/Thread-safety section to do this safely.
    return create_engine(database_url, connect_args={"check_same_thread": False})


def init_db(engine) -> None:
    """
    Create all tables defined in models.py, if they don't already exist.
    Safe to call every time the bot starts — it won't overwrite existing
    tables or data.
    """
    Base.metadata.create_all(engine)


def get_session_factory(engine) -> sessionmaker[Session]:
    """
    Returns a factory function that produces new Session objects.
    A Session is SQLAlchemy's unit-of-work object — it tracks changes
    and lets us commit them to the database as a transaction.
    """
    return sessionmaker(bind=engine)