"""
Personal Fitness Logger Telegram Bot
Main entry point for the application.
"""
import logging

from telegram.ext import Application

from config import BOT_TOKEN, validate_config
from handlers.workout_handler import workout_conv_handler
from handlers.daily_handler import daily_conv_handler
from handlers.stats_handler import setup_stats_handlers

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)


def main():
    """Main function to run the bot."""
    
    # Validate configuration
    if not validate_config():
        logger.error("Invalid configuration. Please check your environment variables.")
        return

    # Create application
    app = Application.builder().token(BOT_TOKEN).build()

    # Setup stats and command handlers
    setup_stats_handlers(app)

    # Add conversation handlers
    app.add_handler(workout_conv_handler)
    app.add_handler(daily_conv_handler)

    # Start the bot
    logger.info("Starting Fitness Logger Bot...")
    print("💪 Fitness Logger Bot Running...")

    # Run with long polling
    app.run_polling()


if __name__ == "__main__":
    main()

