"""
/reset command handler — clears a user's conversation history.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from bot.database.engine import get_session_factory
from bot.session.conversation_manager import ConversationManager

logger = logging.getLogger(__name__)


async def reset_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id

    conversation_manager: ConversationManager = context.bot_data["conversation_manager"]
    session_factory = context.bot_data["session_factory"]

    # One database Session per operation — opened, used, and closed here.
    # This scoping (not a long-lived shared session) is what keeps our
    # database access safe under concurrent access from many users.
    with session_factory() as db:
        conversation_manager.clear(db, user_id=user_id)

    logger.info("Reset conversation history for user_id=%s", user_id)
    await update.message.reply_text("Your conversation history has been cleared. Fresh start!")