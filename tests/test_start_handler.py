from unittest.mock import AsyncMock, MagicMock

from bot.handlers.start_handler import start_handler
from bot.session.session_manager import SessionManager


async def test_start_handler_greets_user_and_creates_session():
    session_manager = SessionManager(session_timeout=1800)

    # Build a fake Update/Context that just has the pieces our
    # handler actually touches — we don't need a real Telegram
    # connection to test our own logic.
    update = MagicMock()
    update.effective_user.id = 111
    update.effective_chat.id = 111
    update.message.reply_text = AsyncMock()

    context = MagicMock()
    context.bot_data = {"session_manager": session_manager}

    await start_handler(update, context)

    # Assert the session was actually created
    assert session_manager.session_count() == 1

    # Assert the user got a reply
    update.message.reply_text.assert_awaited_once()
    sent_text = update.message.reply_text.call_args[0][0]
    assert "Hi!" in sent_text