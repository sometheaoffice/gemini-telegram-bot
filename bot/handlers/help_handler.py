"""
/help command handler — lists available commands.
"""

from telegram import Update
from telegram.ext import ContextTypes

HELP_TEXT = (
    "Here's what I can do:\n\n"
    "/start - Start the bot and create your session\n"
    "/help - Show this message\n"
    "/reset - Clear your conversation history\n"
    "/settings - View or change your settings\n"
    "/history - Show recent conversation history\n"
    "/language - Change your language\n"
    "/menu - Show the main menu\n\n"
    "Or just send me any message to chat!"
)


async def help_handler(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    await update.message.reply_text(HELP_TEXT)