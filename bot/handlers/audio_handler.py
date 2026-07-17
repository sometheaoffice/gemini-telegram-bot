"""
Handles incoming audio/voice messages: download -> validate -> send to
Gemini -> reply -> cleanup. Always cleans up the temp file, success or
failure, via try/finally.
"""

import logging
import os
from telegram import Update
from telegram.ext import ContextTypes

from bot.ai.gemini_client import GeminiClient
from bot.security.file_validation import (
    validate_audio_extension, validate_audio_size, FileValidationError,
)
from bot.security.path_safety import build_safe_temp_path
from bot.session.session_manager import SessionManager
from bot.session.conversation_manager import ConversationManager
from bot.session.workflow_state import WorkflowState

logger = logging.getLogger(__name__)


async def audio_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    chat_id = update.effective_chat.id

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
    # Telegram represents audio two ways: update.message.voice (voice
    # notes, always .ogg) or update.message.audio (uploaded audio files,
    # which carry a file_name). We handle both, falling back to a
    # generic name for voice notes.
    tg_file = update.message.voice or update.message.audio
    original_filename = getattr(tg_file, "file_name", None) or "voice.ogg"

    try:
        validate_audio_extension(original_filename)
        validate_audio_size(tg_file.file_size)
    except FileValidationError as e:
        await update.message.reply_text(str(e))
        return

    session.workflow_state = WorkflowState.PROCESSING
    local_path = build_safe_temp_path(user_id, original_filename)

    try:
        telegram_file = await tg_file.get_file()
        await telegram_file.download_to_drive(local_path)
        logger.info("Downloaded audio for user_id=%s to %s", user_id, local_path)

        with session_factory() as db:
            history = conversation_manager.load(db, user_id=user_id)
            reply = await gemini_client.generate_reply_with_audio(
                history=history, audio_file_path=local_path
            )
            conversation_manager.save(
                db, user_id=user_id,
                user_message="[sent an audio message]",
                model_reply=reply,
            )

        await update.message.reply_text(reply)

    except RuntimeError as e:
        logger.error("Audio processing failed for user_id=%s: %s", user_id, e)
        await update.message.reply_text(
            "Sorry, I couldn't process that audio right now. Please try again."
        )

    finally:
        # ALWAYS clean up, whether processing succeeded or failed.
        if os.path.exists(local_path):
            os.remove(local_path)
            logger.debug("Deleted temp file %s", local_path)
        session.workflow_state = WorkflowState.IDLE