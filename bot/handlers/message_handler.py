"""
General text message handler — the core chat loop.
Loads history, calls Gemini, saves the exchange, replies.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from bot.ai.gemini_client import GeminiClient
from bot.session.conversation_manager import ConversationManager
from bot.session.session_manager import SessionManager
from bot.session.workflow_state import WorkflowState

logger = logging.getLogger(__name__)


async def message_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id
    user_text = update.message.text

    session_manager: SessionManager = context.bot_data["session_manager"]
    conversation_manager: ConversationManager = context.bot_data["conversation_manager"]
    gemini_client: GeminiClient = context.bot_data["gemini_client"]
    session_factory = context.bot_data["session_factory"]

    session = await session_manager.get_or_create(user_id=user_id, chat_id=chat_id)

    rate_limiter = context.bot_data["rate_limiter"]
    if not await rate_limiter.allow(user_id):
        await update.message.reply_text(
            "You're sending messages a bit too quickly — please slow down."
        )
        return
    # Right now we only handle the IDLE (free chat) case. As we add
    # audio and confirmations later, this is exactly where we'll branch
    # on session.workflow_state to route to different logic.
    if session.workflow_state != WorkflowState.IDLE:
        await update.message.reply_text(
            "I'm waiting on something else from you right now — "
            "let's finish that first."
        )
        return

    session.workflow_state = WorkflowState.PROCESSING

    try:
        with session_factory() as db:
            history = conversation_manager.load(db, user_id=user_id)
            reply = await gemini_client.generate_reply(history=history, user_message=user_text)
            conversation_manager.save(db, user_id=user_id, user_message=user_text, model_reply=reply)

        await update.message.reply_text(reply)

    except RuntimeError as e:
        # This is the exact error our GeminiClient raises after
        # exhausting retries (Step 11) — we catch it specifically so
        # we can give the user a clean message instead of the bot
        # appearing to hang or crash.
        logger.error("Gemini call failed for user_id=%s: %s", user_id, e)
        await update.message.reply_text(
            "Sorry, I'm having trouble reaching Gemini right now. Please try again shortly."
        )

    finally:
        # Always return to IDLE, even if something failed above —
        # otherwise a user could get permanently stuck unable to chat.
        session.workflow_state = WorkflowState.IDLE