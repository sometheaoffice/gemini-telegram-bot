"""
/menu command — shows an interactive inline keyboard, and handles
button presses (callback queries).
"""

from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ContextTypes

from bot.session.conversation_manager import ConversationManager


def _build_menu_keyboard() -> InlineKeyboardMarkup:
    # callback_data is an arbitrary string WE define, sent back to us
    # when the button is pressed — it's how we know which button fired.
    buttons = [
        [InlineKeyboardButton("📜 History", callback_data="menu:history")],
        [InlineKeyboardButton("🔄 Reset", callback_data="menu:reset")],
        [InlineKeyboardButton("❓ Help", callback_data="menu:help")],
    ]
    return InlineKeyboardMarkup(buttons)


async def menu_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text("Main menu:", reply_markup=_build_menu_keyboard())


async def menu_callback_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    Fires when a user presses one of /menu's buttons. This is a
    DIFFERENT kind of update than a text message — a CallbackQuery —
    which is why it needs its own handler type registered in main.py
    (CallbackQueryHandler, not CommandHandler/MessageHandler).
    """
    query = update.callback_query
    # Telegram requires acknowledging the callback quickly, even if we
    # don't have anything visual to change — otherwise the button shows
    # a perpetual loading spinner on the user's client.
    await query.answer()

    user_id = update.effective_user.id
    action = query.data  # e.g. "menu:history"

    if action == "menu:help":
        from bot.handlers.help_handler import HELP_TEXT
        await query.edit_message_text(HELP_TEXT)

    elif action == "menu:reset":
        session_factory = context.bot_data["session_factory"]
        conversation_manager: ConversationManager = context.bot_data["conversation_manager"]
        with session_factory() as db:
            conversation_manager.clear(db, user_id=user_id)
        await query.edit_message_text("Your conversation history has been cleared.")

    elif action == "menu:history":
        session_factory = context.bot_data["session_factory"]
        conversation_manager: ConversationManager = context.bot_data["conversation_manager"]
        with session_factory() as db:
            history = conversation_manager.load(db, user_id=user_id)
        if not history:
            await query.edit_message_text("No conversation history yet.")
        else:
            recent = history[-6:]
            lines = [f"{'You' if t['role']=='user' else 'Bot'}: {t['content'][:100]}" for t in recent]
            await query.edit_message_text("Recent history:\n\n" + "\n".join(lines))