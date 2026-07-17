"""
/start command handler — greets the user and ensures their session exists.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from bot.session.session_manager import SessionManager

logger = logging.getLogger(__name__)


async def start_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

    session_manager: SessionManager = context.bot_data["session_manager"]
    session = await session_manager.get_or_create(user_id=user_id, chat_id=chat_id)

    logger.info("User %s started the bot", user_id)

    await update.message.reply_text(
        "Hi! I'm your Gemini-powered assistant.\n\n"
        "Just send me a message and I'll respond. "
        "Type /help to see everything I can do."
    )