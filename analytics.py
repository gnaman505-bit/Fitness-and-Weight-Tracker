"""
analytics.py - Data analysis using pandas & numpy
Fitness & Weight Loss Tracker
"""

import pandas as pd
import numpy as np
import sqlite3
from database import DB_NAME


def load_table(table_name, user_id=None):
    """Load a database table into a pandas DataFrame."""
    conn = sqlite3.connect(DB_NAME)
    if user_id:
        df = pd.read_sql_query(
            f"SELECT * FROM {table_name} WHERE user_id = ? ORDER BY date",
            conn, params=(user_id,)
        )
    else:
        df = pd.read_sql_query(f"SELECT * FROM {table_name}", conn)
    conn.close()
    if 'date' in df.columns:
        df['date'] = pd.to_datetime(df['date'])
    return df


# ─── WEIGHT ANALYTICS ────────────────────────────────────────────────────────

def weight_summary(user_id):
    df = load_table("weight_logs", user_id)
    if df.empty:
        print("⚠️  No weight data found.")
        return None

    summary = {
        "Total Entries":     len(df),
        "Start Weight (kg)": df['weight_kg'].iloc[0],
        "Current Weight (kg)": df['weight_kg'].iloc[-1],
        "Min Weight (kg)":   df['weight_kg'].min(),
        "Max Weight (kg)":   df['weight_kg'].max(),
        "Avg Weight (kg)":   round(df['weight_kg'].mean(), 2),
        "Total Lost (kg)":   round(df['weight_kg'].iloc[0] - df['weight_kg'].iloc[-1], 2),
        "Std Deviation":     round(df['weight_kg'].std(), 2),
    }
    # 7-day rolling average
    df['7d_avg'] = df['weight_kg'].rolling(window=7, min_periods=1).mean()
    return df, summary


def bmi_analysis(user_id):
    """Calculate BMI over time using height from users table."""
    conn = sqlite3.connect(DB_NAME)
    user = pd.read_sql_query("SELECT * FROM users WHERE id = ?", conn, params=(user_id,))
    conn.close()

    if user.empty or user['height_cm'].iloc[0] is None:
        print("⚠️  Height not set for user.")
        return None

    height_m = user['height_cm'].iloc[0] / 100
    df = load_table("weight_logs", user_id)
    if df.empty:
        return None

    df['bmi'] = (df['weight_kg'] / (height_m ** 2)).round(2)
    df['bmi_category'] = df['bmi'].apply(classify_bmi)
    return df[['date', 'weight_kg', 'bmi', 'bmi_category']]


def classify_bmi(bmi):
    if bmi < 18.5:
        return "Underweight"
    elif bmi < 25:
        return "Normal"
    elif bmi < 30:
        return "Overweight"
    else:
        return "Obese"


# ─── WORKOUT ANALYTICS ───────────────────────────────────────────────────────

def workout_summary(user_id):
    df = load_table("workout_logs", user_id)
    if df.empty:
        print("⚠️  No workout data found.")
        return None

    summary = {
        "Total Workouts":          len(df),
        "Total Duration (mins)":   df['duration_mins'].sum(),
        "Avg Duration (mins)":     round(df['duration_mins'].mean(), 1),
        "Total Calories Burned":   df['calories_burned'].sum(),
        "Avg Calories/Session":    round(df['calories_burned'].mean(), 1),
        "Most Common Workout":     df['workout_type'].mode()[0],
    }

    # Workouts per type
    by_type = df.groupby('workout_type').agg(
        sessions=('id', 'count'),
        total_mins=('duration_mins', 'sum'),
        total_calories=('calories_burned', 'sum')
    ).reset_index()

    # Weekly trend
    df['week'] = df['date'].dt.to_period('W').astype(str)
    weekly = df.groupby('week').agg(
        sessions=('id', 'count'),
        total_mins=('duration_mins', 'sum'),
        total_calories=('calories_burned', 'sum')
    ).reset_index()

    return df, summary, by_type, weekly


# ─── NUTRITION ANALYTICS ─────────────────────────────────────────────────────

def nutrition_summary(user_id):
    df = load_table("nutrition_logs", user_id)
    if df.empty:
        print("⚠️  No nutrition data found.")
        return None

    daily = df.groupby('date').agg(
        total_calories=('calories', 'sum'),
        total_protein=('protein_g', 'sum'),
        total_carbs=('carbs_g', 'sum'),
        total_fat=('fat_g', 'sum'),
    ).reset_index()

    summary = {
        "Days Tracked":          len(daily),
        "Avg Daily Calories":    round(daily['total_calories'].mean(), 1),
        "Max Daily Calories":    daily['total_calories'].max(),
        "Min Daily Calories":    daily['total_calories'].min(),
        "Avg Protein/day (g)":   round(daily['total_protein'].mean(), 1),
        "Avg Carbs/day (g)":     round(daily['total_carbs'].mean(), 1),
        "Avg Fat/day (g)":       round(daily['total_fat'].mean(), 1),
    }
    return daily, summary


# ─── GOAL PROGRESS ───────────────────────────────────────────────────────────

def goal_progress(user_id):
    conn = sqlite3.connect(DB_NAME)
    goals = pd.read_sql_query(
        "SELECT * FROM goals WHERE user_id = ?", conn, params=(user_id,)
    )
    conn.close()

    if goals.empty:
        print("⚠️  No goals set.")
        return None

    results = []
    for _, g in goals.iterrows():
        current = None
        if g['goal_type'] == 'weight_kg':
            wdf = load_table("weight_logs", user_id)
            if not wdf.empty:
                current = wdf['weight_kg'].iloc[-1]
        elif g['goal_type'] == 'calories_burned':
            wdf = load_table("workout_logs", user_id)
            if not wdf.empty:
                current = wdf['calories_burned'].sum()
        elif g['goal_type'] == 'workout_days':
            wdf = load_table("workout_logs", user_id)
            if not wdf.empty:
                current = wdf['date'].nunique()

        if current is not None:
            progress = round((current / g['target_value']) * 100, 1)
            results.append({
                "Goal":     g['goal_type'],
                "Target":   g['target_value'],
                "Current":  current,
                "Progress": f"{progress}%",
                "Deadline": g['target_date'] or "—"
            })

    return pd.DataFrame(results)


if __name__ == "__main__":
    uid = 1
    result = weight_summary(uid)
    if result:
        df, summary = result
        print("\n📊 Weight Summary:")
        for k, v in summary.items():
            print(f"  {k}: {v}")

    bmi = bmi_analysis(uid)
    if bmi is not None:
        print("\n📊 BMI Analysis:")
        print(bmi.tail())
