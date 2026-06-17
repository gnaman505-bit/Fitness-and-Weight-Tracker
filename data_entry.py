"""
data_entry.py - Functions to insert data into the database
Fitness & Weight Loss Tracker
"""

from database import get_connection
from datetime import date


# ─── USER MANAGEMENT ────────────────────────────────────────────────────────

def create_user(name, age, gender, height_cm):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO users (name, age, gender, height_cm)
        VALUES (?, ?, ?, ?)
    """, (name, age, gender, height_cm))
    conn.commit()
    user_id = cursor.lastrowid
    conn.close()
    print(f"✅ User '{name}' created with ID {user_id}.")
    return user_id


def get_all_users():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users")
    users = cursor.fetchall()
    conn.close()
    return users


def get_user(user_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()
    return user


# ─── WEIGHT LOGGING ──────────────────────────────────────────────────────────

def log_weight(user_id, weight_kg, log_date=None, notes=""):
    log_date = log_date or str(date.today())
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO weight_logs (user_id, date, weight_kg, notes)
        VALUES (?, ?, ?, ?)
    """, (user_id, log_date, weight_kg, notes))
    conn.commit()
    conn.close()
    print(f"✅ Weight {weight_kg} kg logged for {log_date}.")


# ─── WORKOUT LOGGING ─────────────────────────────────────────────────────────

def log_workout(user_id, workout_type, duration_mins, calories_burned=None, log_date=None, notes=""):
    log_date = log_date or str(date.today())
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO workout_logs (user_id, date, workout_type, duration_mins, calories_burned, notes)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (user_id, log_date, workout_type, duration_mins, calories_burned, notes))
    conn.commit()
    conn.close()
    print(f"✅ Workout '{workout_type}' ({duration_mins} mins) logged for {log_date}.")


# ─── NUTRITION LOGGING ───────────────────────────────────────────────────────

def log_nutrition(user_id, calories, meal_type="Meal", protein_g=0, carbs_g=0, fat_g=0, log_date=None, notes=""):
    log_date = log_date or str(date.today())
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO nutrition_logs (user_id, date, meal_type, calories, protein_g, carbs_g, fat_g, notes)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
    """, (user_id, log_date, meal_type, calories, protein_g, carbs_g, fat_g, notes))
    conn.commit()
    conn.close()
    print(f"✅ Nutrition log: {calories} kcal ({meal_type}) for {log_date}.")


# ─── GOALS ───────────────────────────────────────────────────────────────────

def set_goal(user_id, goal_type, target_value, target_date=None):
    """
    goal_type: 'weight_kg', 'calories_burned', 'workout_days'
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO goals (user_id, goal_type, target_value, target_date)
        VALUES (?, ?, ?, ?)
    """, (user_id, goal_type, target_value, target_date))
    conn.commit()
    conn.close()
    print(f"✅ Goal set: {goal_type} = {target_value} by {target_date or 'no deadline'}.")


if __name__ == "__main__":
    # Quick smoke test
    from database import initialize_db
    initialize_db()
    uid = create_user("Arjun", 25, "Male", 175)
    log_weight(uid, 82.5)
    log_workout(uid, "Running", 30, 300)
    log_nutrition(uid, 600, "Breakfast", protein_g=40, carbs_g=60, fat_g=15)
    set_goal(uid, "weight_kg", 75, "2025-12-31")
