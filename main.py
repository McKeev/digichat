"""
DigiChat - Conversational Investment Platform
Main entry point for the Telegram bot application.

Author: DigiChat Team
Date: October 12, 2025
"""

import sys
from bot.telegram_bot import DigiChatBot
from utils.logger import setup_logger

logger = setup_logger(__name__)


def main():
    """
    Main function to start the DigiChat bot.
    """
    try:
        # Create and run the bot
        bot = DigiChatBot()
        bot.run()

    except KeyboardInterrupt:
        logger.info("Bot stopped by user (Ctrl+C)")
        print("\n\n👋 DigiChat bot stopped. Goodbye!")
        sys.exit(0)

    except Exception as e:
        logger.critical(f"Critical error: {str(e)}", exc_info=True)
        print(f"\n❌ Critical error: {str(e)}")
        sys.exit(1)


if __name__ == "__main__":
    main()
