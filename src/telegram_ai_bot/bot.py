import logging
import os

from dotenv import load_dotenv
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    ConversationHandler,
    MessageHandler,
    filters,
)

from .llm import (
    WAITING_FOR_CODE,
    WAITING_FOR_URL,
    cancel,
    explain,
    receive_code,
    receive_url,
    start_scrape,
)

load_dotenv()

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)

logger = logging.getLogger(__name__)


def main():
    bot_token = os.getenv("BOT_TOKEN")
    if bot_token is None:
        logger.error("Missing BOT_TOKEN environment variable")
        raise RuntimeError("Missing BOT_TOKEN environment variable")
    logger.info("Bot is starting. Adding handlers.")
    application = ApplicationBuilder().token(bot_token).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help))
    application.add_error_handler(error_handler)
    explain_conversation = ConversationHandler(
        entry_points=[CommandHandler("explain", explain)],
        states={
            WAITING_FOR_CODE: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_code)
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    application.add_handler(explain_conversation)
    scrape_conversation = ConversationHandler(
        entry_points=[CommandHandler("scrape", start_scrape)],
        states={
            WAITING_FOR_URL: [
                MessageHandler(filters.TEXT & ~filters.COMMAND, receive_url)
            ]
        },
        fallbacks=[CommandHandler("cancel", cancel)],
    )
    application.add_handler(scrape_conversation)
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, echo))
    application.run_polling()
    logger.info("Application is polling")


async def start(update, context):
    await update.message.reply_text("Hello!")


async def help(update, context):
    await update.message.reply_text(
        "Avaliable commands:\n"
        "/help - Lists all avaliable commands\n"
        "/start - Starts the bot\n"
        "/explain - Explains the code provided after\n"
        "/scrape - Displays the contents of the web page provided after"
    )


async def echo(update, context):
    await update.message.reply_text(
        "Use commands to interact with the bot. Type /help for a list of commands."
    )


async def error_handler(update, context):
    logger.error("Exception while handling an update: %s", context.error)
    await update.message.reply_text(
        "An error occurred while processing your request. Please try again later."
    )

if __name__ == "__main__":
    main()
