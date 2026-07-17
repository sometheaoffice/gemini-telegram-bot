"""
Application entry point. Builds all shared objects (config, database,
Gemini client, session managers), registers handlers, and starts polling.
"""

import logging
from logging.handlers import RotatingFileHandler

from telegram.ext import Application, CommandHandler, MessageHandler, filters

from bot.config.settings import load_settings
from bot.database.engine import get_engine, init_db, get_session_factory
from bot.ai.gemini_client import GeminiClient
from bot.session.session_manager import SessionManager
from bot.session.conversation_manager import ConversationManager

from bot.handlers.start_handler import start_handler
from bot.handlers.help_handler import help_handler
from bot.handlers.reset_handler import reset_handler
from bot.handlers.message_handler import message_handler

from telegram.ext import CallbackQueryHandler
from bot.database.settings_repository import SettingsRepository
from bot.handlers.settings_handler import settings_handler
from bot.handlers.history_handler import history_handler
from bot.handlers.language_handler import language_handler
from bot.handlers.menu_handler import menu_handler, menu_callback_handler
from bot.handlers.audio_handler import audio_handler
from telegram.ext import MessageHandler, filters
from bot.security.rate_limiter import RateLimiter
from bot.handlers.error_handler import global_error_handler

def configure_logging() -> None:
    formatter = logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)

    # RotatingFileHandler caps log file size and keeps a few backups,
    # so logs don't grow forever and eventually fill your disk.
    file_handler = RotatingFileHandler(
        "bot.log", maxBytes=5 * 1024 * 1024, backupCount=3  # 5 MB per file, keep 3 old ones
    )
    file_handler.setFormatter(formatter)

    root_logger = logging.getLogger()
    root_logger.setLevel(logging.INFO)
    root_logger.addHandler(console_handler)
    root_logger.addHandler(file_handler)
logger = logging.getLogger(__name__)


def main() -> None:
    # call this at the very top of main()
    configure_logging()
    settings = load_settings()
    settings_repo = SettingsRepository()

    # --- Database ---
    engine = get_engine(settings.database_url)
    init_db(engine)
    session_factory = get_session_factory(engine)

    # --- Core services (built once, shared everywhere) ---
    gemini_client = GeminiClient(api_key=settings.gemini_api_key)
    session_manager = SessionManager(session_timeout=settings.session_timeout)
    conversation_manager = ConversationManager(max_history=settings.max_history)

    # --- Telegram application ---
    application = Application.builder().token(settings.bot_token).build()

    # Stash shared objects where every handler can reach them via context.bot_data
    rate_limiter = RateLimiter(max_requests=10, window_seconds=60)  # 10 msgs/minute
    application.bot_data["rate_limiter"] = rate_limiter
    application.bot_data["settings_repo"] = settings_repo
    application.bot_data["session_factory"] = session_factory
    application.bot_data["gemini_client"] = gemini_client
    application.bot_data["session_manager"] = session_manager
    application.bot_data["conversation_manager"] = conversation_manager

    # --- Register handlers ---
    application.add_handler(CommandHandler("start", start_handler))
    application.add_handler(CommandHandler("help", help_handler))
    application.add_handler(CommandHandler("reset", reset_handler))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, message_handler))
    application.add_handler(MessageHandler(filters.VOICE | filters.AUDIO, audio_handler))
    application.add_handler(CommandHandler("settings", settings_handler))
    application.add_handler(CommandHandler("history", history_handler))
    application.add_handler(CommandHandler("language", language_handler))
    application.add_handler(CommandHandler("menu", menu_handler))
    application.add_handler(CallbackQueryHandler(menu_callback_handler))
    application.add_error_handler(global_error_handler)

    logger.info("Starting bot (polling)...")
    application.run_polling()


if __name__ == "__main__":
    main()