"""
Shared pytest fixtures. conftest.py is pytest's special filename —
fixtures defined here are automatically available to every test file
in this folder, no import needed.
"""

import pytest
from sqlalchemy.orm import Session

from bot.database.engine import get_engine, init_db, get_session_factory


@pytest.fixture
def db_session():
    """
    A fresh, in-memory SQLite database for a single test. Using
    ':memory:' means it exists only for this test's duration and
    is automatically discarded afterward — never touches disk,
    never risks colliding with real data or other tests.
    """
    engine = get_engine("sqlite:///:memory:")
    init_db(engine)
    SessionFactory = get_session_factory(engine)

    with SessionFactory() as session:
        yield session