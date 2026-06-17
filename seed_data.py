"""
seed_data.py - Populate the database with realistic sample data
Fitness & Weight Loss Tracker
"""

import numpy as np
from datetime import date, timedelta
from database import initialize_db, get_connection
from data_entry import create_user, log_weight, log_workout, log_nutrition, set_goal

np.random.seed(42)

WORKOUT_TYPES = ["Running", "Cycling", "Weight Training", "Yoga", "Swimming", "HIIT"]
MEAL_TYPES    = ["Breakfast", "Lunch", "Dinner", "Snack"]

CALORIE_MAP = {
    "Running":         10,   # per min
    "Cycling":         8,
    "Weight Training": 7,
    "Yoga":            4,
    "Swimming":        11,
    "HIIT":            12,
}


def seed(days=60):
    initialize_db()

    # Check if user already exists
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id FROM users WHERE name = 'Arjun Sharma'")
    existing = cursor.fetchone()
    conn.close()

    if existing:
        print(f"ℹ️  Sample user already exists (ID {existing['id']}). Skipping seed.")
        return existing['id']

    # Create user
    uid = create_user("Arjun Sharma", age=27, gender="Male", height_cm=175)

    start = date.today() - timedelta(days=days)
    weight = 88.0   # starting weight

    for i in range(days):
        day = start + timedelta(days=i)
        day_str = str(day)

        # Weight: gradual decline with noise
        weight += np.random.normal(-0.12, 0.25)
        weight = max(weight, 70)
        log_weight(uid, round(weight, 1), day_str)

        # Workouts: 5 days a week on average
        if np.random.random() > 0.3:
            wtype    = np.random.choice(WORKOUT_TYPES)
            duration = int(np.random.normal(45, 10))
            duration = max(15, min(90, duration))
            calories = round(CALORIE_MAP[wtype] * duration * np.random.uniform(0.9, 1.1))
            log_workout(uid, wtype, duration, calories, day_str)

        # Nutrition: 2-3 meals per day
        for meal in np.random.choice(MEAL_TYPES, size=np.random.randint(2, 4), replace=False):
            calories  = int(np.random.normal(500, 120))
            calories  = max(200, min(900, calories))
            protein   = round(np.random.uniform(20, 50), 1)
            carbs     = round(np.random.uniform(40, 100), 1)
            fat       = round(np.random.uniform(10, 30), 1)
            log_nutrition(uid, calories, meal, protein, carbs, fat, day_str)

    # Set goals
    set_goal(uid, "weight_kg",       75,  str(date.today() + timedelta(days=90)))
    set_goal(uid, "calories_burned", 15000, str(date.today() + timedelta(days=30)))
    set_goal(uid, "workout_days",    40,  str(date.today() + timedelta(days=60)))

    print(f"\n✅ Seeded {days} days of data for user '{uid}'.")
    return uid


if __name__ == "__main__":
    seed(60)
