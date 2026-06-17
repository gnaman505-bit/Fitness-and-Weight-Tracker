"""
main.py - CLI entry point for the Fitness & Weight Loss Tracker
Fitness & Weight Loss Tracker
"""

from database import initialize_db
from data_entry import create_user, get_all_users, log_weight, log_workout, log_nutrition, set_goal
from reports import weekly_report, calorie_balance_report
from visualizations import generate_all_charts
from seed_data import seed


def print_menu():
    print("""
╔══════════════════════════════════════════╗
║   🏋️  FITNESS & WEIGHT LOSS TRACKER      ║
╠══════════════════════════════════════════╣
║  1. Create new user                      ║
║  2. Log weight                           ║
║  3. Log workout                          ║
║  4. Log nutrition                        ║
║  5. Set a goal                           ║
║  6. View weekly report                   ║
║  7. View calorie balance report          ║
║  8. Generate all charts                  ║
║  9. Load sample data (demo)              ║
║  0. Exit                                 ║
╚══════════════════════════════════════════╝
""")


def select_user():
    users = get_all_users()
    if not users:
        print("⚠️  No users found. Create a user first.")
        return None
    print("\nAvailable users:")
    for u in users:
        print(f"  [{u['id']}] {u['name']} (Age: {u['age']}, Height: {u['height_cm']}cm)")
    uid = int(input("Enter user ID: "))
    return uid


def main():
    initialize_db()

    while True:
        print_menu()
        choice = input("Select option: ").strip()

        if choice == "1":
            name      = input("Name: ")
            age       = int(input("Age: "))
            gender    = input("Gender (Male/Female/Other): ")
            height    = float(input("Height (cm): "))
            create_user(name, age, gender, height)

        elif choice == "2":
            uid = select_user()
            if uid:
                weight = float(input("Weight (kg): "))
                notes  = input("Notes (optional): ")
                log_weight(uid, weight, notes=notes)

        elif choice == "3":
            uid = select_user()
            if uid:
                wtype    = input("Workout type (e.g. Running, Yoga, HIIT): ")
                duration = int(input("Duration (mins): "))
                cals     = input("Calories burned (leave blank to skip): ")
                notes    = input("Notes (optional): ")
                log_workout(uid, wtype, duration,
                            float(cals) if cals else None,
                            notes=notes)

        elif choice == "4":
            uid = select_user()
            if uid:
                meal     = input("Meal type (Breakfast/Lunch/Dinner/Snack): ")
                calories = float(input("Calories: "))
                protein  = float(input("Protein (g): ") or 0)
                carbs    = float(input("Carbs (g): ") or 0)
                fat      = float(input("Fat (g): ") or 0)
                notes    = input("Notes (optional): ")
                log_nutrition(uid, calories, meal, protein, carbs, fat, notes=notes)

        elif choice == "5":
            uid = select_user()
            if uid:
                print("Goal types: weight_kg | calories_burned | workout_days")
                gtype    = input("Goal type: ")
                target   = float(input("Target value: "))
                deadline = input("Target date (YYYY-MM-DD, optional): ") or None
                set_goal(uid, gtype, target, deadline)

        elif choice == "6":
            uid = select_user()
            if uid:
                weekly_report(uid)

        elif choice == "7":
            uid = select_user()
            if uid:
                calorie_balance_report(uid)

        elif choice == "8":
            uid = select_user()
            if uid:
                generate_all_charts(uid)

        elif choice == "9":
            days = input("Days of sample data to generate (default 60): ").strip()
            seed(int(days) if days else 60)

        elif choice == "0":
            print("👋 Goodbye! Stay fit!")
            break
        else:
            print("⚠️  Invalid option. Try again.")


if __name__ == "__main__":
    main()
