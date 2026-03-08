"""
Workout logging handler for Fitness Logger Bot.
"""
import asyncio
import logging
from datetime import datetime
from typing import Dict

from telegram import Update
from telegram.ext import (
    ConversationHandler,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    filters,
    ContextTypes
)

from config import (
    WORKOUT,
    EXERCISE,
    INPUT_SET,
    POST_LOG,
    REST_SECONDS,
    AUTHORIZED_USER
)
from keyboards import (
    get_workout_keyboard,
    get_exercise_keyboard,
    get_post_log_keyboard,
    get_cancel_keyboard
)
from database import log_set, check_new_pr, init_sheets

logger = logging.getLogger(__name__)

# Initialize sheets globally
logs_sheet, daily_sheet = init_sheets()

# =========================
# AUTHORIZATION
# =========================

def authorized(update: Update) -> bool:
    """Check if user is authorized."""
    return update.effective_user.id == AUTHORIZED_USER


# =========================
# WORKOUT START
# =========================

async def workout_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Start workout logging conversation."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return ConversationHandler.END

    await update.message.reply_text(
        "💪 <b>Log Workout</b>\n\nSelect your workout type:",
        reply_markup=get_workout_keyboard(),
        parse_mode="HTML"
    )

    return WORKOUT


# =========================
# SELECT WORKOUT
# =========================

async def select_workout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle workout type selection."""
    query = update.callback_query
    await query.answer()

    workout = query.data
    context.user_data["workout"] = workout

    keyboard = get_exercise_keyboard(workout)

    await query.edit_message_text(
        f"📋 <b>{workout}</b>\n\nSelect an exercise:",
        reply_markup=keyboard,
        parse_mode="HTML"
    )

    return EXERCISE


# =========================
# SELECT EXERCISE
# =========================

async def select_exercise(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle exercise selection."""
    query = update.callback_query
    await query.answer()

    exercise = query.data
    context.user_data["exercise"] = exercise

    await query.edit_message_text(
        f"🏋️ <b>{exercise}</b>\n\n"
        "Enter weight and reps (space separated)\n"
        "Example: <code>80 10</code>",
        parse_mode="HTML"
    )

    return INPUT_SET


# =========================
# INPUT SET
# =========================

async def input_set(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle weight and reps input."""
    text = update.message.text.strip()
    parts = text.split()

    # Check for cancel
    if text.lower() == "/cancel":
        await update.message.reply_text("❌ Workout cancelled.")
        return ConversationHandler.END

    if len(parts) < 2:
        await update.message.reply_text(
            "⚠️ Please enter weight and reps.\n"
            "Example: <code>80 10</code>",
            parse_mode="HTML"
        )
        return INPUT_SET

    try:
        weight = float(parts[0])
        reps = int(parts[1])

        if weight <= 0 or reps <= 0:
            raise ValueError

    except (ValueError, IndexError):
        await update.message.reply_text(
            "⚠️ Invalid input. Please enter valid weight and reps.\n"
            "Example: <code>80 10</code>",
            parse_mode="HTML"
        )
        return INPUT_SET

    workout = context.user_data["workout"]
    exercise = context.user_data["exercise"]

    # Log the set
    log_set(logs_sheet, workout, exercise, weight, reps)

    # Check for PR
    is_new_pr = check_new_pr(logs_sheet, exercise, weight)

    response_text = f"✅ Set logged: <b>{weight}kg</b> × <b>{reps} reps</b>"

    if is_new_pr:
        response_text += "\n\n🔥 <b>NEW PERSONAL RECORD!</b>"

    # Show post-log keyboard
    await update.message.reply_text(
        response_text,
        reply_markup=get_post_log_keyboard(),
        parse_mode="HTML"
    )

    return POST_LOG


# =========================
# REST TIMER
# =========================

async def rest_timer(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle rest timer functionality."""
    query = update.callback_query
    await query.answer()

    # Calculate remaining time if user is in a conversation
    user_data = context.user_data
    start_time = user_data.get("rest_start")
    
    if start_time:
        elapsed = (datetime.now() - start_time).total_seconds()
        remaining = REST_SECONDS - elapsed
        
        if remaining > 0:
            await query.message.reply_text(
                f"⏳ Already resting. {int(remaining)}s remaining."
            )
            return POST_LOG
    
    # Start new rest timer
    user_data["rest_start"] = datetime.now()
    
    await query.message.reply_text(
        f"⏳ Resting for {REST_SECONDS} seconds..."
    )

    await asyncio.sleep(REST_SECONDS)

    user_data.pop("rest_start", None)
    
    await query.message.reply_text("💪 Rest complete! Ready for next set.")

    # Re-show post-log keyboard
    await query.message.reply_text(
        "What's next?",
        reply_markup=get_post_log_keyboard()
    )


# =========================
# POST LOG MENU
# =========================

async def post_log(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle post-log actions."""
    query = update.callback_query
    await query.answer()

    action = query.data

    if action == "again":
        # Add another set
        exercise = context.user_data["exercise"]

        await query.edit_message_text(
            f"🏋️ <b>{exercise}</b>\n\n"
            "Enter weight and reps:\n"
            "Example: <code>80 10</code>",
            parse_mode="HTML"
        )

        return INPUT_SET

    if action == "rest":
        # Start rest timer
        await rest_timer(update, context)
        return POST_LOG

    if action == "back":
        # Change exercise
        workout = context.user_data["workout"]

        keyboard = get_exercise_keyboard(workout)

        await query.edit_message_text(
            f"📋 <b>{workout}</b>\n\nSelect an exercise:",
            reply_markup=keyboard,
            parse_mode="HTML"
        )

        return EXERCISE

    if action == "finish":
        # Finish workout
        workout = context.user_data.get("workout", "Workout")
        
        await query.edit_message_text(
            f"🎉 <b>Workout Completed!</b>\n\n"
            f"Great job on your {workout}!",
            parse_mode="HTML"
        )

        # Clear user data
        context.user_data.clear()

        return ConversationHandler.END

    if action == "cancel":
        await query.edit_message_text("❌ Workout cancelled.")
        context.user_data.clear()
        return ConversationHandler.END


# =========================
# CANCEL COMMAND
# =========================

async def cancel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /cancel command."""
    await update.message.reply_text("❌ Workout cancelled.")
    context.user_data.clear()
    return ConversationHandler.END


# =========================
# CONVERSATION HANDLER
# =========================

workout_conv_handler = ConversationHandler(
    entry_points=[CommandHandler("workout", workout_start)],

    states={
        WORKOUT: [CallbackQueryHandler(select_workout)],
        EXERCISE: [CallbackQueryHandler(select_exercise)],
        INPUT_SET: [
            MessageHandler(filters.TEXT & ~filters.COMMAND, input_set)
        ],
        POST_LOG: [CallbackQueryHandler(post_log)]
    },

    fallbacks=[
        CommandHandler("cancel", cancel)
    ],

    name="workout_conversation",
    persistent=False
)

