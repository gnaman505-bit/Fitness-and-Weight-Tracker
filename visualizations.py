"""
visualizations.py - Charts and plots using matplotlib
Fitness & Weight Loss Tracker
"""

import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import numpy as np
import os
from analytics import (
    weight_summary, bmi_analysis,
    workout_summary, nutrition_summary, goal_progress,
    load_table
)

OUTPUT_DIR = "charts"
os.makedirs(OUTPUT_DIR, exist_ok=True)

STYLE = {
    "bg":       "#1e1e2e",
    "panel":    "#2a2a3d",
    "accent1":  "#7c3aed",
    "accent2":  "#06b6d4",
    "accent3":  "#f59e0b",
    "accent4":  "#10b981",
    "accent5":  "#ef4444",
    "text":     "#e2e8f0",
    "subtext":  "#94a3b8",
}

def _apply_dark_style(fig, axes):
    fig.patch.set_facecolor(STYLE["bg"])
    for ax in (axes if hasattr(axes, '__iter__') else [axes]):
        ax.set_facecolor(STYLE["panel"])
        ax.tick_params(colors=STYLE["text"])
        ax.xaxis.label.set_color(STYLE["text"])
        ax.yaxis.label.set_color(STYLE["text"])
        ax.title.set_color(STYLE["text"])
        for spine in ax.spines.values():
            spine.set_edgecolor(STYLE["subtext"])


# ─── 1. WEIGHT PROGRESS CHART ────────────────────────────────────────────────

def plot_weight_progress(user_id):
    result = weight_summary(user_id)
    if not result:
        return

    df, summary = result
    fig, ax = plt.subplots(figsize=(12, 5))
    _apply_dark_style(fig, ax)

    ax.plot(df['date'], df['weight_kg'], color=STYLE["accent1"], linewidth=2, marker='o', markersize=4, label='Daily Weight')
    ax.plot(df['date'], df['7d_avg'],    color=STYLE["accent2"], linewidth=2, linestyle='--', label='7-Day Avg')

    ax.fill_between(df['date'], df['weight_kg'], alpha=0.1, color=STYLE["accent1"])
    ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
    ax.xaxis.set_major_locator(mdates.AutoDateLocator())
    plt.xticks(rotation=30)

    ax.set_title("⚖️  Weight Progress Over Time", fontsize=15, pad=12)
    ax.set_xlabel("Date")
    ax.set_ylabel("Weight (kg)")
    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"])

    # Annotations
    start = df['weight_kg'].iloc[0]
    end   = df['weight_kg'].iloc[-1]
    lost  = start - end
    ax.annotate(f"Lost {lost:.1f} kg", xy=(df['date'].iloc[-1], end),
                xytext=(-80, 20), textcoords='offset points',
                arrowprops=dict(arrowstyle='->', color=STYLE["accent4"]),
                color=STYLE["accent4"], fontsize=10)

    plt.tight_layout()
    path = f"{OUTPUT_DIR}/weight_progress.png"
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"📈 Saved: {path}")


# ─── 2. BMI TREND CHART ──────────────────────────────────────────────────────

def plot_bmi_trend(user_id):
    df = bmi_analysis(user_id)
    if df is None or df.empty:
        return

    fig, ax = plt.subplots(figsize=(12, 5))
    _apply_dark_style(fig, ax)

    colors_map = {"Normal": STYLE["accent4"], "Overweight": STYLE["accent3"],
                  "Obese": STYLE["accent5"], "Underweight": STYLE["accent2"]}

    ax.plot(df['date'], df['bmi'], color=STYLE["accent1"], linewidth=2, marker='o', markersize=4)

    # BMI reference bands
    for (low, high, label, color) in [
        (0, 18.5, "Underweight", STYLE["accent2"]),
        (18.5, 25, "Normal",     STYLE["accent4"]),
        (25, 30,   "Overweight", STYLE["accent3"]),
        (30, 45,   "Obese",      STYLE["accent5"]),
    ]:
        ax.axhspan(low, high, alpha=0.08, color=color, label=label)

    ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
    plt.xticks(rotation=30)
    ax.set_title("📊 BMI Trend Over Time", fontsize=15, pad=12)
    ax.set_xlabel("Date")
    ax.set_ylabel("BMI")
    ax.set_ylim(10, 45)
    ax.legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"], loc='upper right')

    plt.tight_layout()
    path = f"{OUTPUT_DIR}/bmi_trend.png"
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"📈 Saved: {path}")


# ─── 3. WORKOUT BREAKDOWN ────────────────────────────────────────────────────

def plot_workout_breakdown(user_id):
    result = workout_summary(user_id)
    if not result:
        return

    df, summary, by_type, weekly = result
    fig, axes = plt.subplots(1, 2, figsize=(14, 5))
    _apply_dark_style(fig, axes)

    # Pie chart — sessions by workout type
    colors = [STYLE["accent1"], STYLE["accent2"], STYLE["accent3"], STYLE["accent4"], STYLE["accent5"]]
    axes[0].pie(
        by_type['sessions'], labels=by_type['workout_type'],
        colors=colors[:len(by_type)], autopct='%1.1f%%',
        textprops={'color': STYLE["text"]},
        wedgeprops={'edgecolor': STYLE["bg"], 'linewidth': 2}
    )
    axes[0].set_title("🏋️  Workout Type Distribution", fontsize=13)

    # Bar chart — weekly calories burned
    axes[1].bar(weekly['week'], weekly['total_calories'],
                color=STYLE["accent2"], edgecolor=STYLE["bg"], linewidth=0.5)
    axes[1].set_title("🔥 Weekly Calories Burned", fontsize=13)
    axes[1].set_xlabel("Week")
    axes[1].set_ylabel("Calories")
    plt.setp(axes[1].xaxis.get_majorticklabels(), rotation=30, ha='right')

    plt.tight_layout()
    path = f"{OUTPUT_DIR}/workout_breakdown.png"
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"📈 Saved: {path}")


# ─── 4. NUTRITION DASHBOARD ──────────────────────────────────────────────────

def plot_nutrition_dashboard(user_id):
    result = nutrition_summary(user_id)
    if not result:
        return

    daily, summary = result
    fig, axes = plt.subplots(2, 2, figsize=(14, 9))
    _apply_dark_style(fig, axes.flatten())

    # Calories over time
    axes[0, 0].fill_between(daily['date'], daily['total_calories'], alpha=0.4, color=STYLE["accent3"])
    axes[0, 0].plot(daily['date'], daily['total_calories'], color=STYLE["accent3"], linewidth=2)
    axes[0, 0].axhline(daily['total_calories'].mean(), color=STYLE["accent5"], linestyle='--', linewidth=1.2, label=f"Avg {summary['Avg Daily Calories']} kcal")
    axes[0, 0].set_title("🍽️  Daily Calorie Intake", fontsize=12)
    axes[0, 0].set_ylabel("Calories (kcal)")
    axes[0, 0].legend(facecolor=STYLE["panel"], labelcolor=STYLE["text"])

    # Macros bar chart
    macros = ['Protein (g)', 'Carbs (g)', 'Fat (g)']
    values = [summary['Avg Protein/day (g)'], summary['Avg Carbs/day (g)'], summary['Avg Fat/day (g)']]
    macro_colors = [STYLE["accent4"], STYLE["accent2"], STYLE["accent3"]]
    axes[0, 1].bar(macros, values, color=macro_colors, edgecolor=STYLE["bg"], linewidth=0.8)
    axes[0, 1].set_title("💪 Avg Daily Macros", fontsize=12)
    axes[0, 1].set_ylabel("Grams")
    for i, v in enumerate(values):
        axes[0, 1].text(i, v + 0.5, f"{v}g", ha='center', color=STYLE["text"], fontsize=10)

    # Protein trend
    axes[1, 0].plot(daily['date'], daily['total_protein'], color=STYLE["accent4"], linewidth=2, marker='o', markersize=3)
    axes[1, 0].set_title("🥩 Daily Protein Intake", fontsize=12)
    axes[1, 0].set_ylabel("Protein (g)")

    # Macro ratio donut
    avg_cal_from = {
        "Protein": summary['Avg Protein/day (g)'] * 4,
        "Carbs":   summary['Avg Carbs/day (g)'] * 4,
        "Fat":     summary['Avg Fat/day (g)'] * 9,
    }
    axes[1, 1].pie(
        avg_cal_from.values(), labels=avg_cal_from.keys(),
        colors=[STYLE["accent4"], STYLE["accent2"], STYLE["accent3"]],
        autopct='%1.1f%%', startangle=90,
        wedgeprops={'edgecolor': STYLE["bg"], 'linewidth': 2, 'width': 0.6},
        textprops={'color': STYLE["text"]}
    )
    axes[1, 1].set_title("🥗 Calorie Share by Macro", fontsize=12)

    for ax in axes.flatten():
        if hasattr(ax.xaxis, 'get_majorticklabels'):
            plt.setp(ax.xaxis.get_majorticklabels(), rotation=20)

    plt.suptitle("Nutrition Dashboard", fontsize=16, color=STYLE["text"], y=1.01)
    plt.tight_layout()
    path = f"{OUTPUT_DIR}/nutrition_dashboard.png"
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"📈 Saved: {path}")


# ─── 5. GOAL PROGRESS CHART ──────────────────────────────────────────────────

def plot_goal_progress(user_id):
    df = goal_progress(user_id)
    if df is None or df.empty:
        return

    df['progress_num'] = df['Progress'].str.replace('%', '').astype(float).clip(0, 100)
    fig, ax = plt.subplots(figsize=(10, max(4, len(df) * 1.5)))
    _apply_dark_style(fig, ax)

    colors = [STYLE["accent4"] if p >= 100 else STYLE["accent2"] if p >= 50 else STYLE["accent3"]
              for p in df['progress_num']]

    bars = ax.barh(df['Goal'], df['progress_num'], color=colors, edgecolor=STYLE["bg"], linewidth=0.8, height=0.5)
    ax.axvline(100, color=STYLE["subtext"], linestyle='--', linewidth=1)
    ax.set_xlim(0, 110)
    ax.set_xlabel("Progress (%)")
    ax.set_title("🎯 Goal Progress", fontsize=15, pad=12)

    for bar, (_, row) in zip(bars, df.iterrows()):
        ax.text(bar.get_width() + 1, bar.get_y() + bar.get_height() / 2,
                f"{row['Progress']}  (Target: {row['Target']})", va='center',
                color=STYLE["text"], fontsize=9)

    plt.tight_layout()
    path = f"{OUTPUT_DIR}/goal_progress.png"
    plt.savefig(path, dpi=150)
    plt.close()
    print(f"📈 Saved: {path}")


# ─── GENERATE ALL CHARTS ─────────────────────────────────────────────────────

def generate_all_charts(user_id):
    print(f"\n🎨 Generating all charts for user {user_id}...\n")
    plot_weight_progress(user_id)
    plot_bmi_trend(user_id)
    plot_workout_breakdown(user_id)
    plot_nutrition_dashboard(user_id)
    plot_goal_progress(user_id)
    print(f"\n✅ All charts saved to '{OUTPUT_DIR}/' folder.")


if __name__ == "__main__":
    generate_all_charts(1)
