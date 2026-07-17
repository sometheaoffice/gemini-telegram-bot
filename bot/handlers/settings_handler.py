"""
/settings command — shows current settings; supports /settings key=value
to update one.
"""

import logging
from telegram import Update
from telegram.ext import ContextTypes

from bot.database.settings_repository import SettingsRepository

logger = logging.getLogger(__name__)

ALLOWED_KEYS = {"tone", "reply_length"}  # whitelist — see Security note below


async def settings_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    user_id = update.effective_user.id
    session_factory = context.bot_data["session_factory"]
    settings_repo: SettingsRepository = context.bot_data["settings_repo"]

    args = context.args  # words after the command, e.g. ["tone=formal"]

    with session_factory() as db:
        if not args:
            # No arguments: show current settings
            current = settings_repo.get_all(db, user_id=user_id)
            if not current:
                await update.message.reply_text(
                    "You have no custom settings yet.\n"
                    "Set one with: /settings tone=formal\n"
                    f"Allowed keys: {', '.join(ALLOWED_KEYS)}"
                )
            else:
                lines = "\n".join(f"{k} = {v}" for k, v in current.items())
                await update.message.reply_text(f"Your current settings:\n{lines}")
            return

        # With arguments: parse and update
        raw = args[0]
        if "=" not in raw:
            await update.message.reply_text("Usage: /settings key=value")
            return

        key, value = raw.split("=", maxsplit=1)
        key = key.strip().lower()
        value = value.strip()

        if key not in ALLOWED_KEYS:
            await update.message.reply_text(
                f"Unknown setting '{key}'. Allowed keys: {', '.join(ALLOWED_KEYS)}"
            )
            return

        settings_repo.set(db, user_id=user_id, key=key, value=value)
        logger.info("User %s set setting %s=%s", user_id, key, value)
        await update.message.reply_text(f"Updated: {key} = {value}")