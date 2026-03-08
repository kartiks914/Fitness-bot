"""
Database operations for Fitness Logger Bot.
Handles all Google Sheets interactions.
"""
import os
import base64
import logging
from datetime import datetime
from typing import List, Dict, Optional, Tuple

import gspread
from google.oauth2.service_account import Credentials

from config import SHEET_ID, LOGS_HEADERS, DAILY_HEADERS

logger = logging.getLogger(__name__)

# =========================
# GOOGLE SHEETS SETUP
# =========================


def get_credentials() -> Credentials:
    """Load Google credentials from environment variable."""
    base64_creds = os.getenv("GOOGLE_CREDENTIALS_BASE64")
    
    if not base64_creds:
        raise ValueError("GOOGLE_CREDENTIALS_BASE64 environment variable not set")
    
    with open("service_account.json", "wb") as f:
        f.write(base64.b64decode(base64_creds))
    
    SCOPES = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive"
    ]
    
    return Credentials.from_service_account_file(
        "service_account.json",
        scopes=SCOPES
    )


def init_sheets() -> Tuple[gspread.Worksheet, gspread.Worksheet]:
    """Initialize and return worksheet references."""
    credentials = get_credentials()
    gc = gspread.authorize(credentials)
    sheet = gc.open_by_key(SHEET_ID)
    
    logs_sheet = sheet.worksheet("Logs")
    daily_sheet = sheet.worksheet("Daily_Tracker")
    
    return logs_sheet, daily_sheet


# =========================
# WORKOUT LOG OPERATIONS
# =========================


def log_set(
    logs_sheet: gspread.Worksheet,
    workout: str,
    exercise: str,
    weight: float,
    reps: int
) -> None:
    """Log a single set to the workout logs."""
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
    
    logs_sheet.append_row([
        timestamp,
        workout,
        exercise,
        weight,
        reps
    ])
    
    logger.info(f"Logged: {exercise} - {weight}kg x {reps} reps")


def get_exercise_records(
    logs_sheet: gspread.Worksheet,
    exercise: str
) -> List[Dict]:
    """Get all records for a specific exercise."""
    records = logs_sheet.get_all_records()
    
    return [
        r for r in records
        if r.get("Exercise", "").lower() == exercise.lower()
    ]


def get_all_records(logs_sheet: gspread.Worksheet) -> List[Dict]:
    """Get all workout records."""
    return logs_sheet.get_all_records()


def get_exercise_pr(logs_sheet: gspread.Worksheet, exercise: str) -> Optional[float]:
    """Get the personal record (max weight) for an exercise."""
    records = get_exercise_records(logs_sheet, exercise)
    
    if not records:
        return None
    
    weights = [float(r.get("Weight", 0)) for r in records if r.get("Weight")]
    
    return max(weights) if weights else None


def check_new_pr(
    logs_sheet: gspread.Worksheet,
    exercise: str,
    weight: float
) -> bool:
    """Check if the given weight is a new personal record."""
    current_pr = get_exercise_pr(logs_sheet, exercise)
    
    if current_pr is None:
        return True
    
    return weight >= current_pr


# =========================
# DAILY TRACKER OPERATIONS
# =========================


def log_daily(
    daily_sheet: gspread.Worksheet,
    weight: float,
    steps: int,
    calories: Optional[int] = None,
    notes: Optional[str] = None
) -> None:
    """Log daily health metrics."""
    date = datetime.now().strftime("%Y-%m-%d")
    
    row_data = [date, weight, steps]
    
    if calories is not None:
        row_data.append(calories)
    else:
        row_data.append("")
    
    if notes:
        row_data.append(notes)
    else:
        row_data.append("")
    
    daily_sheet.append_row(row_data)
    
    logger.info(f"Logged daily: {weight}kg, {steps} steps")


def get_daily_records(daily_sheet: gspread.Worksheet) -> List[Dict]:
    """Get all daily health records."""
    return daily_sheet.get_all_records()


def get_latest_weight(daily_sheet: gspread.Worksheet) -> Optional[float]:
    """Get the most recent weight entry."""
    records = get_daily_records(daily_sheet)
    
    if not records:
        return None
    
    # Find the most recent non-empty weight
    for record in reversed(records):
        if record.get("Weight"):
            return float(record["Weight"])
    
    return None


# =========================
# STATISTICS OPERATIONS
# =========================


def get_weekly_stats(logs_sheet: gspread.Worksheet) -> Dict:
    """Get statistics for the past week."""
    from datetime import timedelta
    
    records = get_all_records(logs_sheet)
    last_week = datetime.now() - timedelta(days=7)
    
    volume = 0
    sets = 0
    workouts = set()
    
    for r in records:
        try:
            date = datetime.strptime(r.get("Timestamp", ""), "%Y-%m-%d %H:%M")
            
            if date > last_week:
                weight = float(r.get("Weight", 0))
                reps = int(r.get("Reps", 0))
                
                volume += weight * reps
                sets += 1
                workouts.add(r.get("Workout", ""))
        except (ValueError, TypeError):
            continue
    
    return {
        "volume": volume,
        "sets": sets,
        "workouts": len(workouts)
    }


def get_exercise_stats(
    logs_sheet: gspread.Worksheet,
    exercise: str
) -> Dict:
    """Get statistics for a specific exercise."""
    records = get_exercise_records(logs_sheet, exercise)
    
    if not records:
        return {}
    
    weights = []
    volume = 0
    total_reps = 0
    
    for r in records:
        try:
            w = float(r.get("Weight", 0))
            reps = int(r.get("Reps", 0))
            
            weights.append(w)
            volume += w * reps
            total_reps += reps
        except (ValueError, TypeError):
            continue
    
    return {
        "max_weight": max(weights) if weights else 0,
        "min_weight": min(weights) if weights else 0,
        "avg_weight": sum(weights) / len(weights) if weights else 0,
        "total_volume": volume,
        "total_reps": total_reps,
        "total_sets": len(records)
    }


def get_all_prs(logs_sheet: gspread.Worksheet) -> Dict[str, float]:
    """Get personal records for all exercises."""
    records = get_all_records(logs_sheet)
    
    prs = {}
    
    for r in records:
        exercise = r.get("Exercise", "")
        
        if not exercise:
            continue
        
        try:
            weight = float(r.get("Weight", 0))
        except (ValueError, TypeError):
            continue
        
        if exercise not in prs or weight > prs[exercise]:
            prs[exercise] = weight
    
    return prs

