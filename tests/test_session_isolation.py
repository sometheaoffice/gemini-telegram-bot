"""
Verifies that UserSession and ConversationHistory NEVER leak between
different users — the core guarantee this entire architecture exists
to provide.
"""

import pytest

from bot.session.session_manager import SessionManager
from bot.session.workflow_state import WorkflowState
from bot.session.conversation_manager import ConversationManager


@pytest.fixture
def session_manager():
    return SessionManager(session_timeout=1800)


async def test_two_users_get_different_session_objects(session_manager):
    session_a = await session_manager.get_or_create(user_id=111, chat_id=111)
    session_b = await session_manager.get_or_create(user_id=222, chat_id=222)

    assert session_a is not session_b
    assert session_a.user_id != session_b.user_id


async def test_mutating_one_users_session_does_not_affect_another(session_manager):
    session_a = await session_manager.get_or_create(user_id=111, chat_id=111)
    session_b = await session_manager.get_or_create(user_id=222, chat_id=222)

    session_a.workflow_state = WorkflowState.WAITING_FOR_AUDIO
    session_a.language = "es"

    # Re-fetch B fresh — confirm it's still untouched
    session_b_again = await session_manager.get_or_create(user_id=222, chat_id=222)

    assert session_b_again.workflow_state == WorkflowState.IDLE
    assert session_b_again.language == "en"


async def test_same_user_gets_same_session_object(session_manager):
    session_1 = await session_manager.get_or_create(user_id=111, chat_id=111)
    session_2 = await session_manager.get_or_create(user_id=111, chat_id=111)

    assert session_1 is session_2


def test_conversation_history_is_isolated_per_user(db_session):
    cm = ConversationManager(max_history=20)

    cm.save(db_session, user_id=111, user_message="Hi", model_reply="Hello!")
    cm.save(db_session, user_id=222, user_message="Different topic", model_reply="Noted.")

    history_111 = cm.load(db_session, user_id=111)
    history_222 = cm.load(db_session, user_id=222)

    # The critical assertions: each user's history contains ONLY
    # their own messages — never the other user's content.
    assert len(history_111) == 2
    assert len(history_222) == 2
    assert all("Hi" in turn["content"] or "Hello" in turn["content"] for turn in history_111)
    assert all("Different" in turn["content"] or "Noted" in turn["content"] for turn in history_222)


def test_clearing_one_users_history_does_not_affect_another(db_session):
    cm = ConversationManager(max_history=20)

    cm.save(db_session, user_id=111, user_message="Hi", model_reply="Hello!")
    cm.save(db_session, user_id=222, user_message="Hi", model_reply="Hello!")

    cm.clear(db_session, user_id=111)

    assert cm.load(db_session, user_id=111) == []
    assert len(cm.load(db_session, user_id=222)) == 2  # untouched