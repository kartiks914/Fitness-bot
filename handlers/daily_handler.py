"""
Daily health metrics handler for Fitness Logger Bot.
"""
import logging
from datetime import datetime

from telegram import Update
from telegram.ext import (
    ConversationHandler,
    CommandHandler,
    MessageHandler,
    filters,
    ContextTypes
)

from config import AUTHORIZED_USER
from database import log_daily, init_sheets

logger = logging.getLogger(__name__)

# Initialize sheets globally
logs_sheet, daily_sheet = init_sheets()

# =========================
# STATES
# =========================

DAILY_WEIGHT, DAILY_STEPS, DAILY_CALORIES, DAILY_NOTES = range(4, 8)

# =========================
# AUTHORIZATION
# =========================

def authorized(update: Update) -> bool:
    """Check if user is authorized."""
    return update.effective_user.id == AUTHORIZED_USER


# =========================
# DAILY START
# =========================

async def daily_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start daily metrics logging conversation."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return ConversationHandler.END

    await update.message.reply_text(
        "📊 <b>Daily Health Tracker</b>\n\n"
        "Enter your current weight (kg):\n"
        "Example: <code>81.5</code>",
        parse_mode="HTML"
    )

    return DAILY_WEIGHT


# =========================
# INPUT WEIGHT
# =========================

async def input_weight(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle weight input."""
    text = update.message.text.strip()

    if text.lower() == "/cancel":
        await update.message.reply_text("❌ Daily log cancelled.")
        return ConversationHandler.END

    try:
        weight = float(text)
        
        if weight <= 0 or weight > 500:
            raise ValueError
        
        context.user_data["weight"] = weight
        
    except ValueError:
        await update.message.reply_text(
            "⚠️ Please enter a valid weight.\n"
            "Example: <code>81.5</code>"
        )
        return DAILY_WEIGHT

    await update.message.reply_text(
        "👟 Enter your step count for today:\n"
        "Example: <code>10000</code>"
    )

    return DAILY_STEPS


# =========================
# INPUT STEPS
# =========================

async def input_steps(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle steps input."""
    text = update.message.text.strip()

    if text.lower() == "/cancel":
        await update.message.reply_text("❌ Daily log cancelled.")
        return ConversationHandler.END

    # Skip if empty or "skip"
    if text.lower() in ["skip", "0", "-"]:
        context.user_data["steps"] = 0
        
        # Ask about calories
        await update.message.reply_text(
            "🔥 Enter calories burned today (or /skip):\n"
            "Example: <code>500</code>"
        )
        return DAILY_CALORIES

    try:
        steps = int(text)
        
        if steps < 0:
            raise ValueError
        
        context.user_data["steps"] = steps
        
    except ValueError:
        await update.message.reply_text(
            "⚠️ Please enter a valid number of steps.\n"
            "Example: <code>10000</code>"
        )
        return DAILY_STEPS

    await update.message.reply_text(
        "🔥 Enter calories burned today (or /skip):\n"
        "Example: <code>500</code>"
    )

    return DAILY_CALORIES


# =========================
# INPUT CALORIES
# =========================

async def input_calories(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle calories input."""
    text = update.message.text.strip()

    if text.lower() == "/cancel":
        await update.message.reply_text("❌ Daily log cancelled.")
        return ConversationHandler.END

    if text.lower() == "skip":
        context.user_data["calories"] = None
    else:
        try:
            calories = int(text)
            
            if calories < 0:
                raise ValueError
            
            context.user_data["calories"] = calories
            
        except ValueError:
            await update.message.reply_text(
                "⚠️ Please enter a valid number of calories or /skip."
            )
            return DAILY_CALORIES

    await update.message.reply_text(
        "📝 Add a note (optional, or /skip):\n"
        "Example: <code>Felt great today!</code>"
    )

    return DAILY_NOTES


# =========================
# INPUT NOTES
# =========================

async def input_notes(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle notes input and save daily metrics."""
    text = update.message.text.strip()

    if text.lower() == "/cancel":
        await update.message.reply_text("❌ Daily log cancelled.")
        return ConversationHandler.END

    if text.lower() == "skip":
        context.user_data["notes"] = None
    else:
        context.user_data["notes"] = text

    # Save to database
    weight = context.user_data["weight"]
    steps = context.user_data["steps"]
    calories = context.user_data.get("calories")
    notes = context.user_data.get("notes")

    log_daily(daily_sheet, weight, steps, calories, notes)

    # Build response
    response = (
        f"✅ <b>Daily Metrics Logged!</b>\n\n"
        f"⚖️ Weight: <b>{weight} kg</b>\n"
        f"👟 Steps: <b>{steps:,}</b>"
    )
    
    if calories is not None:
        response += f"\n🔥 Calories: <b>{calories}</b>"
    
    if notes:
        response += f"\n📝 Note: <i>{notes}</i>"

    await update.message.reply_text(response, parse_mode="HTML")

    # Clear user data
    context.user_data.clear()

    return ConversationHandler.END


# =========================
# CANCEL COMMAND
# =========================

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /cancel command."""
    await update.message.reply_text("❌ Daily log cancelled.")
    context.user_data.clear()
    return ConversationHandler.END


# =========================
# CONVERSATION HANDLER
# =========================

daily_conv_handler = ConversationHandler(
    entry_points=[CommandHandler("daily", daily_start)],

    states={
        DAILY_WEIGHT: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, input_weight)
        ],
        DAILY_STEPS: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, input_steps)
        ],
        DAILY_CALORIES: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, input_calories)
        ],
        DAILY_NOTES: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, input_notes)
        ]
    },

    fallbacks=[
        CommandHandler("cancel", cancel)
    ],

    name="daily_conversation",
    persistent=False
)

