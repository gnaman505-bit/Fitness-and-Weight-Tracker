"""
reports.py - Generate text-based progress reports
Fitness & Weight Loss Tracker
"""

import pandas as pd
import numpy as np
from analytics import weight_summary, bmi_analysis, workout_summary, nutrition_summary, goal_progress
from database import get_connection


def divider(char="─", width=55):
    return char * width


def print_header(title):
    print(f"\n{'═' * 55}")
    print(f"  {title}")
    print(f"{'═' * 55}")


def weekly_report(user_id):
    """Print a comprehensive weekly summary report."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM users WHERE id = ?", (user_id,))
    user = cursor.fetchone()
    conn.close()

    if not user:
        print(f"❌ User {user_id} not found.")
        return

    print_header(f"📋 FITNESS REPORT — {user['name'].upper()}")

    # ── Weight ──────────────────────────────────────────────
    print(f"\n  ⚖️  WEIGHT SUMMARY")
    print(f"  {divider()}")
    result = weight_summary(user_id)
    if result:
        df, summary = result
        for k, v in summary.items():
            print(f"  {k:<25} {v}")

    # ── BMI ─────────────────────────────────────────────────
    print(f"\n  📊 BMI STATUS")
    print(f"  {divider()}")
    bmi_df = bmi_analysis(user_id)
    if bmi_df is not None and not bmi_df.empty:
        latest = bmi_df.iloc[-1]
        print(f"  Current BMI:              {latest['bmi']}")
        print(f"  Category:                 {latest['bmi_category']}")

    # ── Workouts ────────────────────────────────────────────
    print(f"\n  🏋️  WORKOUT SUMMARY")
    print(f"  {divider()}")
    w_result = workout_summary(user_id)
    if w_result:
        wdf, wsummary, by_type, weekly = w_result
        for k, v in wsummary.items():
            print(f"  {k:<25} {v}")

        print(f"\n  Sessions by Workout Type:")
        print(f"  {'Type':<20} {'Sessions':>8} {'Duration':>10} {'Calories':>10}")
        print(f"  {divider('-', 50)}")
        for _, row in by_type.iterrows():
            print(f"  {row['workout_type']:<20} {int(row['sessions']):>8} {int(row['total_mins']):>9}m {row['total_calories']:>9.0f}")

    # ── Nutrition ───────────────────────────────────────────
    print(f"\n  🥗 NUTRITION SUMMARY")
    print(f"  {divider()}")
    n_result = nutrition_summary(user_id)
    if n_result:
        ndf, nsummary = n_result
        for k, v in nsummary.items():
            print(f"  {k:<25} {v}")

    # ── Goals ───────────────────────────────────────────────
    print(f"\n  🎯 GOAL PROGRESS")
    print(f"  {divider()}")
    gdf = goal_progress(user_id)
    if gdf is not None and not gdf.empty:
        print(f"  {'Goal':<20} {'Target':>8} {'Current':>10} {'Progress':>10} {'Deadline':>12}")
        print(f"  {divider('-', 65)}")
        for _, row in gdf.iterrows():
            print(f"  {row['Goal']:<20} {row['Target']:>8} {row['Current']:>10} {row['Progress']:>10} {row['Deadline']:>12}")

    print(f"\n{'═' * 55}\n")


def calorie_balance_report(user_id):
    """Compare calories consumed vs burned."""
    print_header("🔥 CALORIE BALANCE REPORT")

    n_result = nutrition_summary(user_id)
    w_result = workout_summary(user_id)

    if not n_result or not w_result:
        print("  ⚠️  Not enough data for calorie balance report.")
        return

    ndf, nsummary = n_result
    wdf, wsummary, _, _ = w_result

    # Merge on date
    merged = pd.merge(
        ndf[['date', 'total_calories']].rename(columns={'total_calories': 'intake'}),
        wdf[['date', 'calories_burned']].groupby('date').sum().reset_index(),
        on='date', how='outer'
    ).fillna(0)

    merged['net_calories'] = merged['intake'] - merged['calories_burned']

    print(f"\n  {'Date':<12} {'Intake':>10} {'Burned':>10} {'Net':>10}")
    print(f"  {divider('-', 44)}")
    for _, row in merged.iterrows():
        net = row['net_calories']
        indicator = "🔴" if net > 500 else "🟢" if net < 0 else "🟡"
        print(f"  {str(row['date'].date()):<12} {row['intake']:>10.0f} {row['calories_burned']:>10.0f} {net:>9.0f} {indicator}")

    avg_net = merged['net_calories'].mean()
    print(f"\n  Average Net Calories/day: {avg_net:.1f} kcal")
    print(f"  {'⚠️  Calorie surplus on average.' if avg_net > 0 else '✅ Calorie deficit on average — great for fat loss!'}")
    print()


if __name__ == "__main__":
    weekly_report(1)
    calorie_balance_report(1)
