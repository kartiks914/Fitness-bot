"""
Configuration module for Fitness Logger Bot.
Handles environment variables and constants.
"""
import os
import logging
from typing import Optional

# =========================
# ENVIRONMENT VARIABLES
# =========================

BOT_TOKEN: Optional[str] = os.getenv("BOT_TOKEN")
SHEET_ID: Optional[str] = os.getenv("SHEET_ID")
AUTHORIZED_USER: Optional[int] = int(os.getenv("AUTHORIZED_USER")) if os.getenv("AUTHORIZED_USER") else None
REST_SECONDS: int = int(os.getenv("REST_SECONDS", "90"))

# =========================
# LOGGING CONFIGURATION
# =========================

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    level=logging.INFO
)

logger = logging.getLogger(__name__)

# =========================
# VALIDATION
# =========================

def validate_config() -> bool:
    """Validate required environment variables."""
    missing = []
    
    if not BOT_TOKEN:
        missing.append("BOT_TOKEN")
    if not SHEET_ID:
        missing.append("SHEET_ID")
    if not AUTHORIZED_USER:
        missing.append("AUTHORIZED_USER")
    
    if missing:
        logger.error(f"Missing required environment variables: {', '.join(missing)}")
        return False
    
    return True

# =========================
# WORKOUT STATES
# =========================

WORKOUT, EXERCISE, INPUT_SET, POST_LOG = range(4)

# =========================
# WORKOUT DEFINITIONS
# =========================

WORKOUTS: dict = {
    "Legs (Quads + Hams + Calves)": [
"Leg Extension",
"Leg Press",
"Squat",
"Hack Squat",
"Bulgarian Lunges",
"Romanian Deadlift (RDL)",
"Seated Leg Curl",
"Lying Leg Curl",
"Standing Calf Raise",
"Seated Calf Raise"
],

"Chest + Biceps": [
"Incline Bench Press",
"Smith Machine Incline Press",
"Dumbbell Incline Fly",
"Decline Bench Press",
"Dumbbell Pullover",
"Dips",
"Dumbbell Curl",
"Barbell Curl",
"Preacher Curl",
"Hammer Curl",
"Concentration Curl"
],

"Back": [
"Straight Arm Pulldown",
"Reverse Grip Lat Pulldown",
"Barbell Bent Over Row",
"Seated Row",
"Deadlift",
"Hyperextension"
],

"Shoulders": [
"Machine Shoulder Press",
"Smith Shoulder Press",
"Dumbbell Shoulder Press",
"Dumbbell Lateral Raise",
"Reverse Pec Fly",
"Dumbbell Front Raise",
"Db Shrugs"
],
    "Custom": [
        "Other"
    ]
}

# =========================
# SHEET HEADERS
# =========================

LOGS_HEADERS = ["Timestamp", "Workout", "Exercise", "Weight", "Reps"]

DAILY_HEADERS = ["Date", "Weight", "Steps", "Calories", "Notes"]

