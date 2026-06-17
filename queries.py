"""
queries.py - Data retrieval functions for the Fitness & Weight Loss Tracker
Covers: filter by date, search by type, range queries, aggregations, comparisons
"""

import sqlite3
import pandas as pd
from database import DB_NAME, get_connection
from datetime import date, timedelta


# ─── HELPERS ─────────────────────────────────────────────────────────────────

def _conn():
    return sqlite3.connect(DB_NAME)


def _df(query, params=()):
    """Run a SELECT query and return a pandas DataFrame."""
    conn = _conn()
    df = pd.read_sql_query(query, conn, params=params)
    conn.close()
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    return df


# ═══════════════════════════════════════════════════════════════════════════════
# WEIGHT QUERIES
# ═══════════════════════════════════════════════════════════════════════════════

def get_weight_by_date(user_id, target_date):
    """Get weight log(s) for a specific date."""
    return _df(
        "SELECT * FROM weight_logs WHERE user_id=? AND date=? ORDER BY date",
        (user_id, str(target_date))
    )


def get_weight_range(user_id, start_date, end_date):
    """Get all weight logs between two dates (inclusive)."""
    return _df(
        "SELECT * FROM weight_logs WHERE user_id=? AND date BETWEEN ? AND ? ORDER BY date",
        (user_id, str(start_date), str(end_date))
    )


def get_weight_last_n_days(user_id, n=7):
    """Get weight logs from the last N days."""
    since = str(date.today() - timedelta(days=n))
    return _df(
        "SELECT * FROM weight_logs WHERE user_id=? AND date >= ? ORDER BY date",
        (user_id, since)
    )


def get_heaviest_weight(user_id):
    """Get the single highest weight entry."""
    return _df(
        "SELECT * FROM weight_logs WHERE user_id=? ORDER BY weight_kg DESC LIMIT 1",
        (user_id,)
    )


def get_lightest_weight(user_id):
    """Get the single lowest weight entry."""
    return _df(
        "SELECT * FROM weight_logs WHERE user_id=? ORDER BY weight_kg ASC LIMIT 1",
        (user_id,)
    )


def get_weight_above(user_id, threshold_kg):
    """Get all entries where weight was above a threshold."""
    return _df(
        "SELECT * FROM weight_logs WHERE user_id=? AND weight_kg > ? ORDER BY date",
        (user_id, threshold_kg)
    )


def get_weight_below(user_id, threshold_kg):
    """Get all entries where weight was below a threshold."""
    return _df(
        "SELECT * FROM weight_logs WHERE user_id=? AND weight_kg < ? ORDER BY date",
        (user_id, threshold_kg)
    )


def get_weight_monthly_avg(user_id):
    """Average weight per calendar month."""
    return _df(
        """
        SELECT strftime('%Y-%m', date) AS month,
               ROUND(AVG(weight_kg), 2) AS avg_weight,
               COUNT(*) AS entries
        FROM weight_logs
        WHERE user_id=?
        GROUP BY month
        ORDER BY month
        """,
        (user_id,)
    )


# ═══════════════════════════════════════════════════════════════════════════════
# WORKOUT QUERIES
# ═══════════════════════════════════════════════════════════════════════════════

def get_workouts_by_type(user_id, workout_type):
    """Get all workouts of a specific type (case-insensitive)."""
    return _df(
        "SELECT * FROM workout_logs WHERE user_id=? AND LOWER(workout_type)=LOWER(?) ORDER BY date DESC",
        (user_id, workout_type)
    )


def get_workouts_by_date(user_id, target_date):
    """Get all workouts on a specific date."""
    return _df(
        "SELECT * FROM workout_logs WHERE user_id=? AND date=? ORDER BY date",
        (user_id, str(target_date))
    )


def get_workouts_range(user_id, start_date, end_date):
    """Get workouts between two dates."""
    return _df(
        "SELECT * FROM workout_logs WHERE user_id=? AND date BETWEEN ? AND ? ORDER BY date",
        (user_id, str(start_date), str(end_date))
    )


def get_workouts_last_n_days(user_id, n=7):
    """Get workouts from the last N days."""
    since = str(date.today() - timedelta(days=n))
    return _df(
        "SELECT * FROM workout_logs WHERE user_id=? AND date >= ? ORDER BY date DESC",
        (user_id, since)
    )


def get_workouts_above_duration(user_id, min_minutes):
    """Get workouts longer than a given duration."""
    return _df(
        "SELECT * FROM workout_logs WHERE user_id=? AND duration_mins > ? ORDER BY duration_mins DESC",
        (user_id, min_minutes)
    )


def get_workouts_above_calories(user_id, min_calories):
    """Get workouts where more than min_calories were burned."""
    return _df(
        "SELECT * FROM workout_logs WHERE user_id=? AND calories_burned > ? ORDER BY calories_burned DESC",
        (user_id, min_calories)
    )


def get_top_calorie_workouts(user_id, n=5):
    """Get the top N workouts by calories burned."""
    return _df(
        "SELECT * FROM workout_logs WHERE user_id=? ORDER BY calories_burned DESC LIMIT ?",
        (user_id, n)
    )


def get_workout_types_list(user_id):
    """Get a list of all distinct workout types the user has done."""
    return _df(
        "SELECT DISTINCT workout_type FROM workout_logs WHERE user_id=? ORDER BY workout_type",
        (user_id,)
    )


def get_workout_stats_by_type(user_id):
    """Aggregated stats per workout type: count, total mins, avg calories."""
    return _df(
        """
        SELECT workout_type,
               COUNT(*) AS sessions,
               SUM(duration_mins) AS total_mins,
               ROUND(AVG(duration_mins), 1) AS avg_mins,
               ROUND(SUM(calories_burned), 0) AS total_calories,
               ROUND(AVG(calories_burned), 1) AS avg_calories
        FROM workout_logs
        WHERE user_id=?
        GROUP BY workout_type
        ORDER BY sessions DESC
        """,
        (user_id,)
    )


def get_workout_streak(user_id):
    """Calculate current consecutive workout day streak."""
    df = _df(
        "SELECT DISTINCT date FROM workout_logs WHERE user_id=? ORDER BY date DESC",
        (user_id,)
    )
    if df.empty:
        return 0
    streak = 0
    check = date.today()
    dates = set(df['date'].dt.date.tolist())
    while check in dates:
        streak += 1
        check -= timedelta(days=1)
    return streak


# ═══════════════════════════════════════════════════════════════════════════════
# NUTRITION QUERIES
# ═══════════════════════════════════════════════════════════════════════════════

def get_nutrition_by_date(user_id, target_date):
    """Get all meal logs for a specific date."""
    return _df(
        "SELECT * FROM nutrition_logs WHERE user_id=? AND date=? ORDER BY meal_type",
        (user_id, str(target_date))
    )


def get_nutrition_range(user_id, start_date, end_date):
    """Get nutrition logs between two dates."""
    return _df(
        "SELECT * FROM nutrition_logs WHERE user_id=? AND date BETWEEN ? AND ? ORDER BY date",
        (user_id, str(start_date), str(end_date))
    )


def get_nutrition_last_n_days(user_id, n=7):
    """Get nutrition logs from the last N days."""
    since = str(date.today() - timedelta(days=n))
    return _df(
        "SELECT * FROM nutrition_logs WHERE user_id=? AND date >= ? ORDER BY date DESC",
        (user_id, since)
    )


def get_nutrition_by_meal_type(user_id, meal_type):
    """Get all logs for a specific meal type (Breakfast, Lunch, etc.)."""
    return _df(
        "SELECT * FROM nutrition_logs WHERE user_id=? AND LOWER(meal_type)=LOWER(?) ORDER BY date DESC",
        (user_id, meal_type)
    )


def get_high_calorie_days(user_id, threshold=2000):
    """Get dates where total calorie intake exceeded threshold."""
    return _df(
        """
        SELECT date, ROUND(SUM(calories), 1) AS total_calories
        FROM nutrition_logs
        WHERE user_id=?
        GROUP BY date
        HAVING total_calories > ?
        ORDER BY total_calories DESC
        """,
        (user_id, threshold)
    )


def get_low_calorie_days(user_id, threshold=1200):
    """Get dates where total calorie intake was below threshold."""
    return _df(
        """
        SELECT date, ROUND(SUM(calories), 1) AS total_calories
        FROM nutrition_logs
        WHERE user_id=?
        GROUP BY date
        HAVING total_calories < ?
        ORDER BY total_calories ASC
        """,
        (user_id, threshold)
    )


def get_daily_nutrition_totals(user_id):
    """Get total calories + macros summed per day."""
    return _df(
        """
        SELECT date,
               ROUND(SUM(calories), 1) AS total_calories,
               ROUND(SUM(protein_g), 1) AS total_protein,
               ROUND(SUM(carbs_g), 1) AS total_carbs,
               ROUND(SUM(fat_g), 1) AS total_fat
        FROM nutrition_logs
        WHERE user_id=?
        GROUP BY date
        ORDER BY date
        """,
        (user_id,)
    )


def get_high_protein_days(user_id, threshold=100):
    """Get dates where total protein exceeded threshold grams."""
    return _df(
        """
        SELECT date, ROUND(SUM(protein_g), 1) AS total_protein
        FROM nutrition_logs
        WHERE user_id=?
        GROUP BY date
        HAVING total_protein > ?
        ORDER BY total_protein DESC
        """,
        (user_id, threshold)
    )


def get_nutrition_monthly_avg(user_id):
    """Average daily calories per month."""
    return _df(
        """
        SELECT strftime('%Y-%m', date) AS month,
               ROUND(AVG(daily_cal), 1) AS avg_daily_calories
        FROM (
            SELECT date, SUM(calories) AS daily_cal
            FROM nutrition_logs
            WHERE user_id=?
            GROUP BY date
        )
        GROUP BY month
        ORDER BY month
        """,
        (user_id,)
    )


# ═══════════════════════════════════════════════════════════════════════════════
# COMBINED / CROSS-TABLE QUERIES
# ═══════════════════════════════════════════════════════════════════════════════

def get_calorie_balance_by_day(user_id):
    """
    Calories IN (nutrition) vs calories OUT (workouts) per day.
    Returns: date, calories_in, calories_out, net_calories
    """
    nutrition = _df(
        """
        SELECT date, SUM(calories) AS calories_in
        FROM nutrition_logs WHERE user_id=? GROUP BY date
        """,
        (user_id,)
    )
    workouts = _df(
        """
        SELECT date, SUM(calories_burned) AS calories_out
        FROM workout_logs WHERE user_id=? GROUP BY date
        """,
        (user_id,)
    )
    if nutrition.empty and workouts.empty:
        return pd.DataFrame()

    merged = pd.merge(nutrition, workouts, on='date', how='outer').fillna(0)
    merged['net_calories'] = merged['calories_in'] - merged['calories_out']
    merged['status'] = merged['net_calories'].apply(
        lambda x: 'Surplus' if x > 0 else 'Deficit'
    )
    return merged.sort_values('date')


def get_active_rest_days(user_id):
    """
    Returns a DataFrame of all logged dates, marking each as
    'Active' (workout exists) or 'Rest' (no workout).
    """
    weight_dates = _df(
        "SELECT DISTINCT date FROM weight_logs WHERE user_id=?", (user_id,)
    )
    workout_dates = _df(
        "SELECT DISTINCT date FROM workout_logs WHERE user_id=?", (user_id,)
    )
    if weight_dates.empty:
        return pd.DataFrame()

    merged = weight_dates.copy()
    workout_set = set(workout_dates['date'].dt.date.tolist()) if not workout_dates.empty else set()
    merged['day_type'] = merged['date'].dt.date.apply(
        lambda d: 'Active' if d in workout_set else 'Rest'
    )
    return merged.sort_values('date')


def get_best_workout_day(user_id):
    """Find the single best workout day (most calories burned)."""
    return _df(
        """
        SELECT date, SUM(calories_burned) AS total_calories,
               SUM(duration_mins) AS total_mins, COUNT(*) AS sessions
        FROM workout_logs
        WHERE user_id=?
        GROUP BY date
        ORDER BY total_calories DESC
        LIMIT 1
        """,
        (user_id,)
    )


def get_worst_nutrition_day(user_id):
    """Find the day with the highest calorie intake."""
    return _df(
        """
        SELECT date, ROUND(SUM(calories), 1) AS total_calories
        FROM nutrition_logs
        WHERE user_id=?
        GROUP BY date
        ORDER BY total_calories DESC
        LIMIT 1
        """,
        (user_id,)
    )


def get_full_day_summary(user_id, target_date):
    """
    Complete summary for a single date:
    weight, all workouts, all meals.
    Returns a dict with 3 DataFrames.
    """
    return {
        "weight":    get_weight_by_date(user_id, target_date),
        "workouts":  get_workouts_by_date(user_id, target_date),
        "nutrition": get_nutrition_by_date(user_id, target_date),
    }


def search_notes(user_id, keyword):
    """
    Search notes across all log tables for a keyword.
    Returns a dict of DataFrames (one per table with matches).
    """
    kw = f"%{keyword}%"
    return {
        "weight_logs": _df(
            "SELECT * FROM weight_logs WHERE user_id=? AND notes LIKE ? ORDER BY date DESC",
            (user_id, kw)
        ),
        "workout_logs": _df(
            "SELECT * FROM workout_logs WHERE user_id=? AND notes LIKE ? ORDER BY date DESC",
            (user_id, kw)
        ),
        "nutrition_logs": _df(
            "SELECT * FROM nutrition_logs WHERE user_id=? AND notes LIKE ? ORDER BY date DESC",
            (user_id, kw)
        ),
    }


# ═══════════════════════════════════════════════════════════════════════════════
# GOAL QUERIES
# ═══════════════════════════════════════════════════════════════════════════════

def get_all_goals(user_id):
    """Retrieve all goals for a user."""
    return _df(
        "SELECT * FROM goals WHERE user_id=? ORDER BY created_at DESC",
        (user_id,)
    )


def get_goals_by_type(user_id, goal_type):
    """Get goals of a specific type."""
    return _df(
        "SELECT * FROM goals WHERE user_id=? AND goal_type=? ORDER BY created_at DESC",
        (user_id, goal_type)
    )


def get_upcoming_goal_deadlines(user_id, within_days=30):
    """Goals with deadlines within the next N days."""
    today = str(date.today())
    future = str(date.today() + timedelta(days=within_days))
    return _df(
        """
        SELECT * FROM goals
        WHERE user_id=? AND target_date BETWEEN ? AND ?
        ORDER BY target_date ASC
        """,
        (user_id, today, future)
    )


# ─── QUICK PRINT HELPER ───────────────────────────────────────────────────────

def print_df(df, title=""):
    """Pretty-print a DataFrame to the terminal."""
    if title:
        print(f"\n{'─'*55}")
        print(f"  {title}")
        print(f"{'─'*55}")
    if df is None or df.empty:
        print("  (no results)")
    else:
        print(df.to_string(index=False))
    print()


# ─── DEMO ─────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    uid = 1

    print_df(get_weight_last_n_days(uid, 7),      "Last 7 days — weight")
    print_df(get_workouts_by_type(uid, "Running"), "All Running workouts")
    print_df(get_top_calorie_workouts(uid, 5),     "Top 5 calorie-burning workouts")
    print_df(get_high_calorie_days(uid, 1800),     "Days with >1800 kcal intake")
    print_df(get_calorie_balance_by_day(uid),      "Calorie balance (in vs out)")
    print_df(get_workout_stats_by_type(uid),       "Stats per workout type")
    print_df(get_daily_nutrition_totals(uid),      "Daily nutrition totals")
    print_df(get_upcoming_goal_deadlines(uid, 90), "Upcoming goal deadlines")

    streak = get_workout_streak(uid)
    print(f"  Current workout streak: {streak} day(s)")
