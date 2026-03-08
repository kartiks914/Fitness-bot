"""
Statistics and progress handlers for Fitness Logger Bot.
"""
import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List

import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np

from telegram import Update
from telegram.ext import (
    CommandHandler,
    ContextTypes
)

from config import AUTHORIZED_USER
from database import (
    get_all_records,
    get_exercise_records,
    get_weekly_stats,
    get_exercise_stats,
    get_all_prs,
    get_daily_records,
    init_sheets
)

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
# START COMMAND
# =========================

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /start command."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return

    await update.message.reply_text(
        "💪 <b>Fitness Logger Bot</b>\n\n"
        "Welcome! Here are available commands:\n\n"
        "🏋️ <b>Logging</b>\n"
        "/workout - Log a workout\n"
        "/daily - Log daily metrics\n\n"
        "📊 <b>Statistics</b>\n"
        "/stats [exercise] - View exercise stats\n"
        "/progress [exercise] - View progress chart\n"
        "/weekly - Weekly training summary\n"
        "/prs - View all personal records\n\n"
        "❓ <b>Help</b>\n"
        "/help - Show this help message",
        parse_mode="HTML"
    )


# =========================
# HELP COMMAND
# =========================

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /help command."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return

    await update.message.reply_text(
        "💪 <b>Fitness Logger Bot - Help</b>\n\n"
        "<b>Commands:</b>\n"
        "/start - Start the bot\n"
        "/workout - Log a workout session\n"
        "/daily - Log daily weight & steps\n"
        "/stats [exercise] - Get exercise statistics\n"
        "/progress [exercise] - Get progress chart\n"
        "/weekly - Weekly training summary\n"
        "/prs - View all personal records\n"
        "/cancel - Cancel current operation\n\n"
        "<b>Tips:</b>\n"
        "• When logging workouts, enter weight and reps separated by space (e.g., '80 10')\n"
        "• Use /stats with an exercise name to see your progress\n"
        "• The progress chart shows your strength gains over time",
        parse_mode="HTML"
    )


# =========================
# STATS COMMAND
# =========================

async def stats(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /stats command."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return

    # Get exercise name from arguments
    if not context.args:
        await update.message.reply_text(
            "⚠️ Please specify an exercise.\n"
            "Usage: /stats <exercise_name>\n"
            "Example: /stats Bench Press"
        )
        return

    exercise = " ".join(context.args)

    # Get exercise stats
    stats_data = get_exercise_stats(logs_sheet, exercise)

    if not stats_data:
        await update.message.reply_text(
            f"📊 No data found for <b>{exercise}</b>",
            parse_mode="HTML"
        )
        return

    # Format response
    response = (
        f"📊 <b>{exercise} Stats</b>\n\n"
        f"🏆 Max Weight: <b>{stats_data['max_weight']:.1f} kg</b>\n"
        f"📉 Min Weight: <b>{stats_data['min_weight']:.1f} kg</b>\n"
        f"📊 Avg Weight: <b>{stats_data['avg_weight']:.1f} kg</b>\n\n"
        f"📈 Total Volume: <b>{stats_data['total_volume']:,.0f} kg</b>\n"
        f"🔄 Total Reps: <b>{stats_data['total_reps']:,}</b>\n"
        f"💪 Total Sets: <b>{stats_data['total_sets']}</b>"
    )

    await update.message.reply_text(response, parse_mode="HTML")


# =========================
# PROGRESS COMMAND
# =========================

async def progress(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /progress command with improved chart."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return

    # Get exercise name from arguments
    if not context.args:
        await update.message.reply_text(
            "⚠️ Please specify an exercise.\n"
            "Usage: /progress <exercise_name>\n"
            "Example: /progress Bench Press"
        )
        return

    exercise = " ".join(context.args)

    # Get exercise records
    records = get_exercise_records(logs_sheet, exercise)

    if not records:
        await update.message.reply_text(
            f"📈 No data found for <b>{exercise}</b>",
            parse_mode="HTML"
        )
        return

    # Parse data for plotting
    dates = []
    weights = []

    for r in records:
        try:
            date_str = r.get("Timestamp", "")
            if date_str:
                date = datetime.strptime(date_str, "%Y-%m-%d %H:%M")
                dates.append(date)
                weights.append(float(r.get("Weight", 0)))
        except (ValueError, TypeError):
            continue

    if not dates:
        await update.message.reply_text(
            f"📈 No valid data for <b>{exercise}</b>",
            parse_mode="HTML"
        )
        return

    # Create chart
    plt.figure(figsize=(10, 6))

    # If we have many data points, show trend line
    if len(dates) > 10:
        # Create x-axis as ordinal for trend line
        x_ordinal = [d.toordinal() for d in dates]
        z = np.polyfit(x_ordinal, weights, 1)
        p = np.poly1d(z)
        
        plt.plot(dates, weights, 'o-', label='Weight', alpha=0.7)
        plt.plot(dates, [p(x) for x in x_ordinal], '--', 
                 label='Trend', color='red', alpha=0.8)
        plt.legend()
    else:
        plt.plot(dates, weights, 'o-', markerfacecolor='blue', 
                markeredgecolor='darkblue', markersize=8)

    plt.title(f'{exercise} - Progress Over Time', fontsize=14, fontweight='bold')
    plt.ylabel('Weight (kg)', fontsize=12)
    plt.xlabel('Date', fontsize=12)
    
    # Format x-axis dates
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.xticks(rotation=45)
    
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    # Save chart
    chart_path = "progress.png"
    plt.savefig(chart_path, dpi=150)
    plt.close()

    # Send chart
    with open(chart_path, "rb") as img:
        await update.message.reply_photo(
            photo=img,
            caption=f"📈 {exercise} Progress"
        )

    # Clean up
    try:
        os.remove(chart_path)
    except:
        pass


# =========================
# WEEKLY COMMAND
# =========================

async def weekly(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /weekly command."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return

    # Get weekly stats
    stats_data = get_weekly_stats(logs_sheet)

    response = (
        "📅 <b>Weekly Training Summary</b>\n\n"
        f"💪 Total Sets: <b>{stats_data['sets']}</b>\n"
        f"📊 Training Volume: <b>{stats_data['volume']:,.0f} kg</b>\n"
        f"🏋️ Workouts: <b>{stats_data['workouts']}</b>"
    )

    await update.message.reply_text(response, parse_mode="HTML")


# =========================
# PERSONAL RECORDS COMMAND
# =========================

async def prs(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /prs command."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return

    # Get all PRs
    prs = get_all_prs(logs_sheet)

    if not prs:
        await update.message.reply_text(
            "🏆 No personal records yet!\n"
            "Start logging workouts to track your PRs."
        )
        return

    # Sort PRs by weight
    sorted_prs = sorted(prs.items(), key=lambda x: x[1], reverse=True)

    # Format response
    response = "🏆 <b>Personal Records</b>\n\n"

    for exercise, weight in sorted_prs:
        response += f"• {exercise}: <b>{weight} kg</b>\n"

    await update.message.reply_text(response, parse_mode="HTML")


# =========================
# BODY WEIGHT TREND
# =========================

async def weight_trend(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handle /weight command to show body weight trend."""
    if not authorized(update):
        await update.message.reply_text("⛔ You are not authorized to use this bot.")
        return

    # Get daily records
    records = get_daily_records(daily_sheet)

    # Parse weight data
    dates = []
    weights = []

    for r in records:
        try:
            date_str = r.get("Date", "")
            weight = r.get("Weight", "")
            
            if date_str and weight:
                date = datetime.strptime(date_str, "%Y-%m-%d")
                dates.append(date)
                weights.append(float(weight))
        except (ValueError, TypeError):
            continue

    if not dates:
        await update.message.reply_text(
            "⚖️ No body weight data found.\n"
            "Use /daily to log your weight."
        )
        return

    # Create chart
    plt.figure(figsize=(10, 6))
    plt.plot(dates, weights, 'o-', markerfacecolor='green', 
            markeredgecolor='darkgreen', markersize=8)

    plt.title('Body Weight Trend', fontsize=14, fontweight='bold')
    plt.ylabel('Weight (kg)', fontsize=12)
    plt.xlabel('Date', fontsize=12)
    
    plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%m/%d'))
    plt.gca().xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.xticks(rotation=45)
    
    plt.grid(True, alpha=0.3)
    plt.tight_layout()

    # Save chart
    chart_path = "weight.png"
    plt.savefig(chart_path, dpi=150)
    plt.close()

    # Send chart
    with open(chart_path, "rb") as img:
        await update.message.reply_photo(
            photo=img,
            caption="⚖️ Body Weight Trend"
        )

    # Clean up
    try:
        os.remove(chart_path)
    except:
        pass


# =========================
# SETUP HANDLERS
# =========================

def setup_stats_handlers(application):
    """Register all stats handlers with the application."""
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("help", help_command))
    application.add_handler(CommandHandler("stats", stats))
    application.add_handler(CommandHandler("progress", progress))
    application.add_handler(CommandHandler("weekly", weekly))
    application.add_handler(CommandHandler("prs", prs))
    application.add_handler(CommandHandler("weight", weight_trend))

