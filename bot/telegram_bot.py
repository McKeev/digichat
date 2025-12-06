"""Telegram Bot - Main bot interface and configuration."""

import os

from telegram.ext import (
    Application,
    CommandHandler,
    MessageHandler,
    CallbackQueryHandler,
    filters,
)
from dotenv import load_dotenv

from bot.handlers import (
    start_command,
    help_command,
    handle_message,
    portfolio_command,
    transactions_command,
    error_handler,
    callback_query_handler,
)
from utils.logger import setup_logger

logger = setup_logger(__name__)

# Load environment variables
load_dotenv()


class DigiChatBot:
    """Main Telegram bot class for DigiChat."""

    def __init__(self):
        """Initialize the bot with configuration."""
        self.token = os.getenv('TELEGRAM_BOT_TOKEN')

        if not self.token:
            raise ValueError(
                "TELEGRAM_BOT_TOKEN not found in environment variables. "
                "Please create a .env file with your bot token."
            )

        self.application = None
        logger.info("DigiChatBot instance created")

    def setup_handlers(self) -> None:
        """Set up command and message handlers."""
        logger.info("Setting up handlers...")

        # Command handlers
        self.application.add_handler(CommandHandler("start", start_command))
        self.application.add_handler(CommandHandler("help", help_command))
        self.application.add_handler(CommandHandler("portfolio", portfolio_command))
        self.application.add_handler(CommandHandler("transactions", transactions_command))
    # Note: /confirm is intentionally not registered. Users must use the
    # inline Confirm button so transactions are tied to the message they
    # received. This prevents accidental or out-of-band confirmations.

        # Inline button callback handler
        self.application.add_handler(CallbackQueryHandler(callback_query_handler))

        # Message handler for text messages
        self.application.add_handler(
            MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message)
        )

        # Error handler
        self.application.add_error_handler(error_handler)

        logger.info("Handlers registered successfully")

    def run(self) -> None:
        """Start the bot and run until interrupted."""
        try:
            logger.info("Building application...")
            self.application = Application.builder().token(self.token).build()

            # Setup handlers
            self.setup_handlers()

            logger.info("Starting DigiChat bot...")
            print("\n" + "=" * 50)
            print("🤖 DigiChat bot started successfully!")
            print("=" * 50)
            print("\nBot is now running and ready to receive messages.")
            print("Press Ctrl+C to stop the bot.\n")

            # Start polling (include callback_query updates so inline buttons work)
            self.application.run_polling(allowed_updates=["message", "callback_query"]) 

        except Exception as e:
            logger.error(f"Failed to start bot: {str(e)}")
            print(f"\n❌ Error starting bot: {str(e)}")
            print("\nPlease check:")
            print("1. Your TELEGRAM_BOT_TOKEN is correct in the .env file")
            print("2. You have an internet connection")
            print(
                "3. All dependencies are installed"
                " (pip install -r requirements.txt)"
            )
            raise
