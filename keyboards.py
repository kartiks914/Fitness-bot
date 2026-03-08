"""
Keyboard layouts for Fitness Logger Bot.
"""
from telegram import InlineKeyboardButton, InlineKeyboardMarkup
from config import WORKOUTS


def get_workout_keyboard() -> InlineKeyboardMarkup:
    """Generate keyboard for workout selection."""
    keyboard = [
        [InlineKeyboardButton(workout, callback_data=workout)]
        for workout in WORKOUTS.keys()
    ]
    return InlineKeyboardMarkup(keyboard)


def get_exercise_keyboard(workout: str) -> InlineKeyboardMarkup:
    """Generate keyboard for exercise selection based on workout type."""
    keyboard = [
        [InlineKeyboardButton(exercise, callback_data=exercise)]
        for exercise in WORKOUTS.get(workout, [])
    ]
    return InlineKeyboardMarkup(keyboard)


def get_post_log_keyboard() -> InlineKeyboardMarkup:
    """Generate keyboard for post-log actions."""
    keyboard = [
        [InlineKeyboardButton("Add Set", callback_data="again")],
        [InlineKeyboardButton("⏱ Rest Timer", callback_data="rest")],
        [InlineKeyboardButton("Change Exercise", callback_data="back")],
        [InlineKeyboardButton("✅ Finish Workout", callback_data="finish")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_main_menu_keyboard() -> InlineKeyboardMarkup:
    """Generate main menu keyboard."""
    keyboard = [
        [InlineKeyboardButton("💪 Log Workout", callback_data="menu_workout")],
        [InlineKeyboardButton("📊 Daily Stats", callback_data="menu_daily")],
        [InlineKeyboardButton("🏆 My PRs", callback_data="menu_prs")],
        [InlineKeyboardButton("📈 Progress", callback_data="menu_progress")]
    ]
    return InlineKeyboardMarkup(keyboard)


def get_cancel_keyboard() -> InlineKeyboardMarkup:
    """Generate cancel keyboard."""
    keyboard = [
        [InlineKeyboardButton("❌ Cancel", callback_data="cancel")]
    ]
    return InlineKeyboardMarkup(keyboard)

