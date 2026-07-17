"""
/history command — shows a summary of the user's recent conversation.
"""

from telegram import Update
from telegram.ext import ContextTypes

from bot.session.conversation_manager import ConversationManager

MAX_DISPLAYED = 6  # most recent turns to show, not the full possibly-long history


async def history_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    session_factory = context.bot_data["session_factory"]
    conversation_manager: ConversationManager = context.bot_data["conversation_manager"]

    with session_factory() as db:
        history = conversation_manager.load(db, user_id=user_id)

    if not history:
        await update.message.reply_text("No conversation history yet — just start chatting!")
        return

    recent = history[-MAX_DISPLAYED:]
    lines = []
    for turn in recent:
        speaker = "You" if turn["role"] == "user" else "Bot"
        # Truncate long messages so /history stays readable
        content = turn["content"]
        if len(content) > 100:
            content = content[:100] + "..."
        lines.append(f"{speaker}: {content}")

    await update.message.reply_text("Recent history:\n\n" + "\n".join(lines))