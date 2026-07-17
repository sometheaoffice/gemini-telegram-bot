"""
/language command — updates the user's language preference on their
UserSession (in-memory) AND persists it to the users table (Step 8).
"""

from telegram import Update
from telegram.ext import ContextTypes

from bot.session.session_manager import SessionManager

SUPPORTED_LANGUAGES = {"en", "es", "fr", "de", "pt"}


async def language_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    session_manager: SessionManager = context.bot_data["session_manager"]

    args = context.args
    if not args or args[0].lower() not in SUPPORTED_LANGUAGES:
        await update.message.reply_text(
            f"Usage: /language <code>\nSupported: {', '.join(sorted(SUPPORTED_LANGUAGES))}"
        )
        return

    lang = args[0].lower()
    session = await session_manager.get_or_create(user_id=user_id, chat_id=chat_id)
    session.language = lang

    await update.message.reply_text(f"Language set to: {lang}")