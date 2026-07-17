"""
Global error handler — the last line of defense for exceptions that
escape individual handlers. Registered once in main.py via
application.add_error_handler().
"""

import logging
import traceback
from telegram import Update
from telegram.ext import ContextTypes

logger = logging.getLogger(__name__)


async def global_error_handler(update: object, context: ContextTypes.DEFAULT_TYPE) -> None:
    """
    update is typed as `object` (not Update) because this handler can
    fire for errors that happen even before an Update was fully parsed.
    """
    logger.error(
        "Unhandled exception while processing update: %s",
        context.error,
        exc_info=context.error,
    )

    # Best-effort: let the affected user know something went wrong,
    # without leaking internal details (stack traces, exception types)
    # to them — that's an information-disclosure risk, not just noise.
    if isinstance(update, Update) and update.effective_message:
        try:
            await update.effective_message.reply_text(
                "Something went wrong on my end. Please try again."
            )
        except Exception:
            # If even sending the error message fails (e.g. network
            # issue), log it but don't let this secondary failure
            # cascade into another unhandled exception.
            logger.error("Failed to notify user of error", exc_info=True)