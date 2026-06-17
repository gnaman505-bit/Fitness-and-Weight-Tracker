"""
gui.py - Full GUI for the Fitness & Weight Loss Tracker
Built with Tkinter + Matplotlib embedded charts
"""

import tkinter as tk
from tkinter import ttk, messagebox, simpledialog
import sqlite3
from datetime import date, datetime
import threading
import os

import matplotlib
matplotlib.use("TkAgg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.dates as mdates
import pandas as pd
import numpy as np

from database import initialize_db, get_connection, DB_NAME
from data_entry import (
    create_user, get_all_users, log_weight,
    log_workout, log_nutrition, set_goal
)
from analytics import (
    weight_summary, bmi_analysis, workout_summary,
    nutrition_summary, goal_progress, load_table
)
from queries import (
    get_weight_range, get_weight_last_n_days, get_weight_above, get_weight_below,
    get_weight_monthly_avg, get_heaviest_weight, get_lightest_weight,
    get_workouts_by_type, get_workouts_range, get_workouts_last_n_days,
    get_workouts_above_duration, get_workouts_above_calories, get_top_calorie_workouts,
    get_workout_stats_by_type, get_workout_streak,
    get_nutrition_by_date, get_nutrition_range, get_nutrition_last_n_days,
    get_high_calorie_days, get_low_calorie_days, get_daily_nutrition_totals,
    get_calorie_balance_by_day, get_best_workout_day, get_full_day_summary,
    get_active_rest_days, search_notes, get_upcoming_goal_deadlines,
)

# ─── THEME ───────────────────────────────────────────────────────────────────
C = {
    "bg":       "#0f0f1a",
    "panel":    "#1a1a2e",
    "card":     "#16213e",
    "border":   "#2a2a4a",
    "accent":   "#7c3aed",
    "accent2":  "#06b6d4",
    "accent3":  "#f59e0b",
    "green":    "#10b981",
    "red":      "#ef4444",
    "text":     "#e2e8f0",
    "subtext":  "#94a3b8",
    "input_bg": "#1e1e3a",
}

FONTS = {
    "title":   ("Segoe UI", 20, "bold"),
    "heading": ("Segoe UI", 13, "bold"),
    "body":    ("Segoe UI", 10),
    "small":   ("Segoe UI", 9),
    "mono":    ("Consolas", 10),
}


def styled_button(parent, text, command, color=None, small=False, **kwargs):
    bg = color or C["accent"]
    f = FONTS["small"] if small else FONTS["body"]
    b = tk.Button(parent, text=text, command=command,
                  bg=bg, fg=C["text"], font=f,
                  relief="flat", cursor="hand2",
                  padx=10 if small else 16, pady=4 if small else 8,
                  activebackground=bg, activeforeground=C["text"],
                  **kwargs)
    return b


def styled_entry(parent, textvariable=None, width=20, **kwargs):
    e = tk.Entry(parent, textvariable=textvariable, width=width,
                 bg=C["input_bg"], fg=C["text"],
                 insertbackground=C["text"],
                 relief="flat", font=FONTS["body"],
                 highlightthickness=1,
                 highlightcolor=C["accent"],
                 highlightbackground=C["border"], **kwargs)
    return e


def styled_label(parent, text, size="body", color=None, **kwargs):
    return tk.Label(parent, text=text, bg=parent.cget("bg"),
                    fg=color or C["text"], font=FONTS[size], **kwargs)


def card_frame(parent, **kwargs):
    f = tk.Frame(parent, bg=C["card"],
                 highlightthickness=1,
                 highlightbackground=C["border"], **kwargs)
    return f


# ─── DELETE FUNCTIONS ─────────────────────────────────────────────────────────

def delete_record(table, record_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f"DELETE FROM {table} WHERE id = ?", (record_id,))
    conn.commit()
    conn.close()


def delete_user(user_id):
    """Delete user and all related records."""
    conn = get_connection()
    cursor = conn.cursor()
    for table in ["weight_logs", "workout_logs", "nutrition_logs", "goals"]:
        cursor.execute(f"DELETE FROM {table} WHERE user_id = ?", (user_id,))
    cursor.execute("DELETE FROM users WHERE id = ?", (user_id,))
    conn.commit()
    conn.close()


# ─── MAIN APP ─────────────────────────────────────────────────────────────────

class FitnessApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("🏋️  Fitness & Weight Loss Tracker")
        self.geometry("1280x800")
        self.minsize(1100, 700)
        self.configure(bg=C["bg"])
        initialize_db()

        self.current_user_id = tk.IntVar(value=0)
        self.current_user_name = tk.StringVar(value="No user selected")

        self._build_ui()
        self._load_users()

    # ── Layout ──────────────────────────────────────────────────────────────

    def _build_ui(self):
        # Sidebar
        self.sidebar = tk.Frame(self, bg=C["panel"], width=220)
        self.sidebar.pack(side="left", fill="y")
        self.sidebar.pack_propagate(False)

        # Main area
        self.main = tk.Frame(self, bg=C["bg"])
        self.main.pack(side="left", fill="both", expand=True)

        self._build_sidebar()
        self._build_pages()
        self._show_page("dashboard")

    def _build_sidebar(self):
        # Logo
        tk.Label(self.sidebar, text="💪 FitTrack", bg=C["panel"],
                 fg=C["accent"], font=("Segoe UI", 16, "bold"),
                 pady=20).pack(fill="x")

        tk.Frame(self.sidebar, bg=C["border"], height=1).pack(fill="x", padx=16)

        # User selector
        user_frame = tk.Frame(self.sidebar, bg=C["panel"], pady=10)
        user_frame.pack(fill="x", padx=12)
        tk.Label(user_frame, text="ACTIVE USER", bg=C["panel"],
                 fg=C["subtext"], font=("Segoe UI", 8)).pack(anchor="w")
        self.user_label = tk.Label(user_frame, textvariable=self.current_user_name,
                                   bg=C["panel"], fg=C["accent2"],
                                   font=("Segoe UI", 10, "bold"), wraplength=180)
        self.user_label.pack(anchor="w")

        self.user_combo = ttk.Combobox(user_frame, state="readonly", width=22)
        self.user_combo.pack(pady=4)
        self.user_combo.bind("<<ComboboxSelected>>", self._on_user_select)

        tk.Frame(self.sidebar, bg=C["border"], height=1).pack(fill="x", padx=16)

        # Nav buttons
        nav_items = [
            ("🏠  Dashboard",    "dashboard"),
            ("⚖️   Weight Log",   "weight"),
            ("🏋️   Workouts",     "workout"),
            ("🥗  Nutrition",    "nutrition"),
            ("🎯  Goals",        "goals"),
            ("📊  Charts",       "charts"),
            ("🔍  Search & Retrieve", "search"),
            ("👥  Users",        "users"),
        ]
        self.nav_buttons = {}
        for label, page in nav_items:
            b = tk.Button(self.sidebar, text=label,
                          command=lambda p=page: self._show_page(p),
                          bg=C["panel"], fg=C["text"],
                          font=FONTS["body"], relief="flat",
                          anchor="w", padx=20, pady=10,
                          activebackground=C["accent"],
                          activeforeground=C["text"],
                          cursor="hand2")
            b.pack(fill="x")
            self.nav_buttons[page] = b

    def _build_pages(self):
        self.pages = {}
        for Page in [DashboardPage, WeightPage, WorkoutPage,
                     NutritionPage, GoalsPage, ChartsPage, SearchPage, UsersPage]:
            name = Page.PAGE_NAME
            frame = Page(self.main, self)
            frame.place(relx=0, rely=0, relwidth=1, relheight=1)
            self.pages[name] = frame

    def _show_page(self, name):
        for page_name, b in self.nav_buttons.items():
            b.configure(bg=C["accent"] if page_name == name else C["panel"])
        page = self.pages[name]
        page.tkraise()
        if hasattr(page, "on_show"):
            page.on_show()

    def _load_users(self):
        users = get_all_users()
        self.users_data = {f"{u['id']} — {u['name']}": u['id'] for u in users}
        self.user_combo['values'] = list(self.users_data.keys())
        if users:
            self.user_combo.current(0)
            self._on_user_select()

    def _on_user_select(self, event=None):
        sel = self.user_combo.get()
        if sel in self.users_data:
            uid = self.users_data[sel]
            self.current_user_id.set(uid)
            name = sel.split("—")[-1].strip()
            self.current_user_name.set(name)
            for page in self.pages.values():
                if hasattr(page, "refresh"):
                    page.refresh()

    def refresh_user_list(self):
        self._load_users()


# ─── BASE PAGE ────────────────────────────────────────────────────────────────

class BasePage(tk.Frame):
    PAGE_NAME = "base"

    def __init__(self, parent, app):
        super().__init__(parent, bg=C["bg"])
        self.app = app

    def uid(self):
        return self.app.current_user_id.get()

    def page_header(self, title, subtitle=""):
        hdr = tk.Frame(self, bg=C["bg"], pady=16)
        hdr.pack(fill="x", padx=28)
        tk.Label(hdr, text=title, bg=C["bg"], fg=C["text"],
                 font=FONTS["title"]).pack(anchor="w")
        if subtitle:
            tk.Label(hdr, text=subtitle, bg=C["bg"],
                     fg=C["subtext"], font=FONTS["small"]).pack(anchor="w")
        tk.Frame(self, bg=C["border"], height=1).pack(fill="x", padx=28, pady=(0, 16))

    def stat_card(self, parent, label, value, color=None):
        f = card_frame(parent, padx=16, pady=12)
        tk.Label(f, text=label, bg=C["card"], fg=C["subtext"],
                 font=FONTS["small"]).pack(anchor="w")
        tk.Label(f, text=value, bg=C["card"],
                 fg=color or C["accent2"], font=("Segoe UI", 18, "bold")).pack(anchor="w")
        return f


# ─── DASHBOARD ────────────────────────────────────────────────────────────────

class DashboardPage(BasePage):
    PAGE_NAME = "dashboard"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.page_header("Dashboard", "Your fitness at a glance")
        self.content = tk.Frame(self, bg=C["bg"])
        self.content.pack(fill="both", expand=True, padx=28)

    def on_show(self):
        self.refresh()

    def refresh(self):
        for w in self.content.winfo_children():
            w.destroy()

        uid = self.uid()
        if not uid:
            styled_label(self.content, "Select a user to view dashboard.").pack(pady=40)
            return

        # Stat cards row
        cards = tk.Frame(self.content, bg=C["bg"])
        cards.pack(fill="x", pady=(0, 16))

        w_result = weight_summary(uid)
        bmi_df = bmi_analysis(uid)
        wo_result = workout_summary(uid)
        n_result = nutrition_summary(uid)

        stats = []
        if w_result:
            _, ws = w_result
            stats.append(("Current Weight", f"{ws['Current Weight (kg)']} kg", C["accent2"]))
            stats.append(("Total Lost", f"{ws['Total Lost (kg)']} kg", C["green"]))
        if bmi_df is not None and not bmi_df.empty:
            b = bmi_df.iloc[-1]
            stats.append(("BMI", str(b['bmi']), C["accent3"]))
        if wo_result:
            _, wos, _, _ = wo_result
            stats.append(("Workouts", str(wos["Total Workouts"]), C["accent"]))
            stats.append(("Cal Burned", f"{int(wos['Total Calories Burned'])}", C["red"]))
        if n_result:
            _, ns = n_result
            stats.append(("Avg Cal/day", str(ns["Avg Daily Calories"]), C["accent3"]))

        for label, value, color in stats:
            c = self.stat_card(cards, label, value, color)
            c.pack(side="left", padx=6, pady=4)

        # Mini weight chart
        if w_result:
            df, _ = w_result
            self._mini_chart(df)

    def _mini_chart(self, df):
        fig, ax = plt.subplots(figsize=(10, 3))
        fig.patch.set_facecolor(C["bg"])
        ax.set_facecolor(C["card"])
        ax.plot(df['date'], df['weight_kg'], color=C["accent"], linewidth=2)
        ax.plot(df['date'], df['7d_avg'], color=C["accent2"], linewidth=1.5, linestyle="--")
        ax.fill_between(df['date'], df['weight_kg'], alpha=0.08, color=C["accent"])
        ax.tick_params(colors=C["subtext"])
        ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
        for spine in ax.spines.values():
            spine.set_edgecolor(C["border"])
        ax.set_title("Weight Progress (with 7-day avg)", color=C["text"], fontsize=11, pad=8)
        plt.tight_layout()

        chart_frame = card_frame(self.content)
        chart_frame.pack(fill="both", expand=True, pady=4)
        canvas = FigureCanvasTkAgg(fig, master=chart_frame)
        canvas.draw()
        canvas.get_tk_widget().pack(fill="both", expand=True, padx=4, pady=4)
        plt.close(fig)


# ─── WEIGHT PAGE ─────────────────────────────────────────────────────────────

class WeightPage(BasePage):
    PAGE_NAME = "weight"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.page_header("Weight Log", "Track your weight over time")
        self._build()

    def _build(self):
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=28)

        # Form card
        form = card_frame(body, padx=20, pady=16)
        form.pack(fill="x", pady=(0, 16))
        styled_label(form, "Log Weight", "heading").grid(row=0, column=0, columnspan=4, sticky="w", pady=(0, 10))

        labels = ["Weight (kg)", "Date (YYYY-MM-DD)", "Notes"]
        self.w_entries = {}
        defaults = ["", str(date.today()), ""]
        for i, (lbl, dflt) in enumerate(zip(labels, defaults)):
            tk.Label(form, text=lbl, bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=1, column=i*2, sticky="w", padx=(0,4))
            var = tk.StringVar(value=dflt)
            e = styled_entry(form, textvariable=var, width=18)
            e.grid(row=1, column=i*2+1, padx=(0, 16))
            self.w_entries[lbl] = var

        styled_button(form, "➕  Log Weight", self._log_weight).grid(row=1, column=6, padx=8)
        form.grid_columnconfigure(6, weight=1)

        # Table
        tbl_frame = card_frame(body)
        tbl_frame.pack(fill="both", expand=True)
        styled_label(tbl_frame, "Weight History", "heading").pack(anchor="w", padx=16, pady=(12, 6))

        cols = ("ID", "Date", "Weight (kg)", "Notes")
        self.w_tree = self._make_tree(tbl_frame, cols)

        btn_row = tk.Frame(tbl_frame, bg=C["card"])
        btn_row.pack(fill="x", padx=16, pady=8)
        styled_button(btn_row, "🗑  Delete Selected", self._delete_weight, color=C["red"], small=True).pack(side="left")
        styled_button(btn_row, "🔄 Refresh", self.refresh, color=C["border"], small=True).pack(side="left", padx=8)

    def _make_tree(self, parent, cols):
        style = ttk.Style()
        style.theme_use("clam")
        style.configure("Dark.Treeview",
                        background=C["card"], foreground=C["text"],
                        fieldbackground=C["card"], rowheight=28,
                        font=FONTS["body"])
        style.configure("Dark.Treeview.Heading",
                        background=C["panel"], foreground=C["subtext"],
                        font=FONTS["small"])
        style.map("Dark.Treeview", background=[("selected", C["accent"])])

        frame = tk.Frame(parent, bg=C["card"])
        frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        tree = ttk.Treeview(frame, columns=cols, show="headings",
                             style="Dark.Treeview", selectmode="browse")
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=140 if col != "Notes" else 250)

        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tree

    def _log_weight(self):
        uid = self.uid()
        if not uid:
            messagebox.showwarning("No user", "Select a user first.")
            return
        try:
            w = float(self.w_entries["Weight (kg)"].get())
            d = self.w_entries["Date (YYYY-MM-DD)"].get()
            n = self.w_entries["Notes"].get()
            log_weight(uid, w, d, n)
            self.refresh()
            messagebox.showinfo("Logged", f"✅ Weight {w} kg logged!")
        except ValueError:
            messagebox.showerror("Error", "Enter a valid weight (number).")

    def _delete_weight(self):
        sel = self.w_tree.selection()
        if not sel:
            messagebox.showwarning("Nothing selected", "Select a row to delete.")
            return
        row = self.w_tree.item(sel[0])["values"]
        if messagebox.askyesno("Confirm Delete", f"Delete weight entry from {row[1]} ({row[2]} kg)?"):
            delete_record("weight_logs", row[0])
            self.refresh()

    def on_show(self):
        self.refresh()

    def refresh(self):
        self.w_tree.delete(*self.w_tree.get_children())
        uid = self.uid()
        if not uid:
            return
        conn = sqlite3.connect(DB_NAME)
        rows = conn.execute("SELECT id, date, weight_kg, notes FROM weight_logs WHERE user_id=? ORDER BY date DESC", (uid,)).fetchall()
        conn.close()
        for r in rows:
            self.w_tree.insert("", "end", values=r)


# ─── WORKOUT PAGE ─────────────────────────────────────────────────────────────

class WorkoutPage(BasePage):
    PAGE_NAME = "workout"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.page_header("Workout Log", "Track your training sessions")
        self._build()

    def _build(self):
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=28)

        form = card_frame(body, padx=20, pady=16)
        form.pack(fill="x", pady=(0, 16))
        styled_label(form, "Log Workout", "heading").grid(row=0, column=0, columnspan=8, sticky="w", pady=(0, 10))

        fields = [("Type", "Running"), ("Duration (min)", "30"),
                  ("Calories", ""), ("Date", str(date.today())), ("Notes", "")]
        self.wo_entries = {}
        for i, (lbl, dflt) in enumerate(fields):
            col = i * 2
            tk.Label(form, text=lbl, bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=1, column=col, sticky="w", padx=(0, 4))
            var = tk.StringVar(value=dflt)
            styled_entry(form, textvariable=var, width=14).grid(row=1, column=col+1, padx=(0, 12))
            self.wo_entries[lbl] = var

        styled_button(form, "➕  Log Workout", self._log_wo).grid(row=1, column=len(fields)*2, padx=8)

        tbl = card_frame(body)
        tbl.pack(fill="both", expand=True)
        styled_label(tbl, "Workout History", "heading").pack(anchor="w", padx=16, pady=(12, 6))

        cols = ("ID", "Date", "Type", "Duration (min)", "Calories", "Notes")
        self.wo_tree = self._make_tree(tbl, cols)

        btn_row = tk.Frame(tbl, bg=C["card"])
        btn_row.pack(fill="x", padx=16, pady=8)
        styled_button(btn_row, "🗑  Delete Selected", self._delete_wo, color=C["red"], small=True).pack(side="left")
        styled_button(btn_row, "🔄 Refresh", self.refresh, color=C["border"], small=True).pack(side="left", padx=8)

    def _make_tree(self, parent, cols):
        frame = tk.Frame(parent, bg=C["card"])
        frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        tree = ttk.Treeview(frame, columns=cols, show="headings",
                             style="Dark.Treeview", selectmode="browse")
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=100 if col != "Notes" else 200)
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tree

    def _log_wo(self):
        uid = self.uid()
        if not uid:
            messagebox.showwarning("No user", "Select a user first.")
            return
        try:
            wtype = self.wo_entries["Type"].get()
            dur = int(self.wo_entries["Duration (min)"].get())
            cal_str = self.wo_entries["Calories"].get()
            cals = float(cal_str) if cal_str else None
            d = self.wo_entries["Date"].get()
            n = self.wo_entries["Notes"].get()
            log_workout(uid, wtype, dur, cals, d, n)
            self.refresh()
            messagebox.showinfo("Logged", f"✅ Workout logged!")
        except ValueError:
            messagebox.showerror("Error", "Check duration and calories are numbers.")

    def _delete_wo(self):
        sel = self.wo_tree.selection()
        if not sel:
            messagebox.showwarning("Nothing selected", "Select a row to delete.")
            return
        row = self.wo_tree.item(sel[0])["values"]
        if messagebox.askyesno("Confirm Delete", f"Delete {row[2]} workout on {row[1]}?"):
            delete_record("workout_logs", row[0])
            self.refresh()

    def on_show(self):
        self.refresh()

    def refresh(self):
        self.wo_tree.delete(*self.wo_tree.get_children())
        uid = self.uid()
        if not uid:
            return
        conn = sqlite3.connect(DB_NAME)
        rows = conn.execute(
            "SELECT id, date, workout_type, duration_mins, calories_burned, notes FROM workout_logs WHERE user_id=? ORDER BY date DESC",
            (uid,)).fetchall()
        conn.close()
        for r in rows:
            self.wo_tree.insert("", "end", values=r)


# ─── NUTRITION PAGE ───────────────────────────────────────────────────────────

class NutritionPage(BasePage):
    PAGE_NAME = "nutrition"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.page_header("Nutrition Log", "Track your meals and macros")
        self._build()

    def _build(self):
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=28)

        form = card_frame(body, padx=20, pady=16)
        form.pack(fill="x", pady=(0, 16))
        styled_label(form, "Log Meal", "heading").grid(row=0, column=0, columnspan=14, sticky="w", pady=(0, 10))

        fields = [("Meal Type", "Breakfast"), ("Calories", "500"),
                  ("Protein (g)", "30"), ("Carbs (g)", "60"),
                  ("Fat (g)", "15"), ("Date", str(date.today())), ("Notes", "")]
        self.n_entries = {}
        for i, (lbl, dflt) in enumerate(fields):
            col = i * 2
            tk.Label(form, text=lbl, bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=1, column=col, sticky="w", padx=(0, 4))
            var = tk.StringVar(value=dflt)
            styled_entry(form, textvariable=var, width=12).grid(row=1, column=col+1, padx=(0, 10))
            self.n_entries[lbl] = var

        styled_button(form, "➕  Log Meal", self._log_n).grid(row=1, column=len(fields)*2, padx=8)

        tbl = card_frame(body)
        tbl.pack(fill="both", expand=True)
        styled_label(tbl, "Nutrition History", "heading").pack(anchor="w", padx=16, pady=(12, 6))

        cols = ("ID", "Date", "Meal", "Calories", "Protein", "Carbs", "Fat", "Notes")
        self.n_tree = self._make_tree(tbl, cols)

        btn_row = tk.Frame(tbl, bg=C["card"])
        btn_row.pack(fill="x", padx=16, pady=8)
        styled_button(btn_row, "🗑  Delete Selected", self._delete_n, color=C["red"], small=True).pack(side="left")
        styled_button(btn_row, "🔄 Refresh", self.refresh, color=C["border"], small=True).pack(side="left", padx=8)

    def _make_tree(self, parent, cols):
        frame = tk.Frame(parent, bg=C["card"])
        frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))
        tree = ttk.Treeview(frame, columns=cols, show="headings",
                             style="Dark.Treeview", selectmode="browse")
        widths = {"ID": 50, "Date": 100, "Meal": 100, "Calories": 80,
                  "Protein": 80, "Carbs": 80, "Fat": 70, "Notes": 200}
        for col in cols:
            tree.heading(col, text=col)
            tree.column(col, width=widths.get(col, 100))
        sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
        tree.configure(yscrollcommand=sb.set)
        tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")
        return tree

    def _log_n(self):
        uid = self.uid()
        if not uid:
            messagebox.showwarning("No user", "Select a user first.")
            return
        try:
            meal = self.n_entries["Meal Type"].get()
            cals = float(self.n_entries["Calories"].get())
            prot = float(self.n_entries["Protein (g)"].get() or 0)
            carbs = float(self.n_entries["Carbs (g)"].get() or 0)
            fat = float(self.n_entries["Fat (g)"].get() or 0)
            d = self.n_entries["Date"].get()
            n = self.n_entries["Notes"].get()
            log_nutrition(uid, cals, meal, prot, carbs, fat, d, n)
            self.refresh()
            messagebox.showinfo("Logged", "✅ Meal logged!")
        except ValueError:
            messagebox.showerror("Error", "Check that numeric fields are filled correctly.")

    def _delete_n(self):
        sel = self.n_tree.selection()
        if not sel:
            messagebox.showwarning("Nothing selected", "Select a row to delete.")
            return
        row = self.n_tree.item(sel[0])["values"]
        if messagebox.askyesno("Confirm Delete", f"Delete {row[2]} entry ({row[3]} kcal) on {row[1]}?"):
            delete_record("nutrition_logs", row[0])
            self.refresh()

    def on_show(self):
        self.refresh()

    def refresh(self):
        self.n_tree.delete(*self.n_tree.get_children())
        uid = self.uid()
        if not uid:
            return
        conn = sqlite3.connect(DB_NAME)
        rows = conn.execute(
            "SELECT id, date, meal_type, calories, protein_g, carbs_g, fat_g, notes FROM nutrition_logs WHERE user_id=? ORDER BY date DESC",
            (uid,)).fetchall()
        conn.close()
        for r in rows:
            self.n_tree.insert("", "end", values=r)


# ─── GOALS PAGE ───────────────────────────────────────────────────────────────

class GoalsPage(BasePage):
    PAGE_NAME = "goals"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.page_header("Goals", "Set and track your fitness targets")
        self._build()

    def _build(self):
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=28)

        form = card_frame(body, padx=20, pady=16)
        form.pack(fill="x", pady=(0, 16))
        styled_label(form, "Set New Goal", "heading").grid(row=0, column=0, columnspan=8, sticky="w", pady=(0, 10))

        tk.Label(form, text="Goal Type", bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=1, column=0, sticky="w")
        self.goal_type = ttk.Combobox(form, values=["weight_kg", "calories_burned", "workout_days"], width=20, state="readonly")
        self.goal_type.current(0)
        self.goal_type.grid(row=1, column=1, padx=(0, 16))

        tk.Label(form, text="Target Value", bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=1, column=2, sticky="w")
        self.goal_val = tk.StringVar()
        styled_entry(form, textvariable=self.goal_val, width=14).grid(row=1, column=3, padx=(0, 16))

        tk.Label(form, text="Deadline (YYYY-MM-DD)", bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=1, column=4, sticky="w")
        self.goal_date = tk.StringVar(value="")
        styled_entry(form, textvariable=self.goal_date, width=14).grid(row=1, column=5, padx=(0, 16))

        styled_button(form, "🎯  Set Goal", self._set_goal).grid(row=1, column=6)

        # Goals table
        tbl = card_frame(body)
        tbl.pack(fill="both", expand=True)
        styled_label(tbl, "Your Goals", "heading").pack(anchor="w", padx=16, pady=(12, 6))

        cols = ("ID", "Goal Type", "Target", "Progress", "Deadline")
        frame = tk.Frame(tbl, bg=C["card"])
        frame.pack(fill="both", expand=True, padx=16)

        style = ttk.Style()
        self.g_tree = ttk.Treeview(frame, columns=cols, show="headings",
                                    style="Dark.Treeview", selectmode="browse")
        widths = {"ID": 50, "Goal Type": 180, "Target": 100, "Progress": 120, "Deadline": 140}
        for col in cols:
            self.g_tree.heading(col, text=col)
            self.g_tree.column(col, width=widths.get(col, 120))
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.g_tree.yview)
        self.g_tree.configure(yscrollcommand=sb.set)
        self.g_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        btn_row = tk.Frame(tbl, bg=C["card"])
        btn_row.pack(fill="x", padx=16, pady=8)
        styled_button(btn_row, "🗑  Delete Goal", self._delete_goal, color=C["red"], small=True).pack(side="left")
        styled_button(btn_row, "🔄 Refresh", self.refresh, color=C["border"], small=True).pack(side="left", padx=8)

    def _set_goal(self):
        uid = self.uid()
        if not uid:
            messagebox.showwarning("No user", "Select a user first.")
            return
        try:
            gtype = self.goal_type.get()
            val = float(self.goal_val.get())
            d = self.goal_date.get() or None
            set_goal(uid, gtype, val, d)
            self.refresh()
            messagebox.showinfo("Goal Set", f"✅ Goal set: {gtype} = {val}")
        except ValueError:
            messagebox.showerror("Error", "Enter a valid target value.")

    def _delete_goal(self):
        sel = self.g_tree.selection()
        if not sel:
            messagebox.showwarning("Nothing selected", "Select a goal to delete.")
            return
        row = self.g_tree.item(sel[0])["values"]
        if messagebox.askyesno("Confirm Delete", f"Delete goal: {row[1]} (target: {row[2]})?"):
            delete_record("goals", row[0])
            self.refresh()

    def on_show(self):
        self.refresh()

    def refresh(self):
        self.g_tree.delete(*self.g_tree.get_children())
        uid = self.uid()
        if not uid:
            return
        gdf = goal_progress(uid)
        # Also get raw IDs
        conn = sqlite3.connect(DB_NAME)
        raw = conn.execute("SELECT id, goal_type, target_value, target_date FROM goals WHERE user_id=?", (uid,)).fetchall()
        conn.close()
        # Build progress map
        prog_map = {}
        if gdf is not None and not gdf.empty:
            for _, row in gdf.iterrows():
                prog_map[row['Goal']] = row['Progress']
        for r in raw:
            progress = prog_map.get(r[1], "—")
            self.g_tree.insert("", "end", values=(r[0], r[1], r[2], progress, r[3] or "—"))


# ─── CHARTS PAGE ──────────────────────────────────────────────────────────────

class ChartsPage(BasePage):
    PAGE_NAME = "charts"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.page_header("Charts", "Visual analytics for your fitness journey")
        self.active_chart = "weight"
        self.start_date = None   # None = no lower bound
        self.end_date = None     # None = no upper bound
        self._build()

    def _build(self):
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=28)

        # ── Chart type selector row ─────────────────────────────────────────
        ctrl = card_frame(body, padx=16, pady=10)
        ctrl.pack(fill="x", pady=(0, 8))
        styled_label(ctrl, "Choose Chart:", "body").pack(side="left", padx=(0, 8))

        charts = [
            ("⚖️ Weight Progress", "weight"),
            ("📊 BMI Trend",        "bmi"),
            ("🏋️ Workouts",         "workout"),
            ("🥗 Nutrition",        "nutrition"),
            ("🎯 Goals",            "goals"),
        ]
        self.chart_buttons = {}
        for label, key in charts:
            b = styled_button(ctrl, label, lambda k=key: self._select_chart(k),
                              color=C["panel"], small=True)
            b.pack(side="left", padx=4)
            self.chart_buttons[key] = b

        # ── Date range row ──────────────────────────────────────────────────
        date_ctrl = card_frame(body, padx=16, pady=10)
        date_ctrl.pack(fill="x", pady=(0, 12))

        styled_label(date_ctrl, "Time Range:", "body").grid(row=0, column=0, sticky="w", padx=(0, 8))

        presets = [
            ("7 Days", 7), ("30 Days", 30), ("90 Days", 90),
            ("This Month", "month"), ("All Time", "all"),
        ]
        self.preset_buttons = {}
        col = 1
        for label, val in presets:
            b = styled_button(date_ctrl, label, lambda v=val: self._apply_preset(v),
                              color=C["panel"], small=True)
            b.grid(row=0, column=col, padx=3)
            self.preset_buttons[val] = b
            col += 1

        tk.Frame(date_ctrl, bg=C["border"], width=1).grid(row=0, column=col, sticky="ns", padx=10)
        col += 1

        tk.Label(date_ctrl, text="From", bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=0, column=col, padx=(0, 4))
        col += 1
        self.start_var = tk.StringVar()
        styled_entry(date_ctrl, textvariable=self.start_var, width=11).grid(row=0, column=col, padx=(0, 8))
        col += 1

        tk.Label(date_ctrl, text="To", bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=0, column=col, padx=(0, 4))
        col += 1
        self.end_var = tk.StringVar()
        styled_entry(date_ctrl, textvariable=self.end_var, width=11).grid(row=0, column=col, padx=(0, 8))
        col += 1

        styled_button(date_ctrl, "Apply", self._apply_custom_range, small=True).grid(row=0, column=col, padx=4)

        self.range_label = tk.Label(date_ctrl, text="Showing: All Time",
                                     bg=C["card"], fg=C["accent2"], font=FONTS["small"])
        self.range_label.grid(row=1, column=0, columnspan=col+1, sticky="w", pady=(6, 0))

        # ── Chart canvas area ───────────────────────────────────────────────
        self.chart_area = card_frame(body)
        self.chart_area.pack(fill="both", expand=True)
        self.canvas_widget = None

        self._apply_preset("all")  # default view

    # ── Date range handling ─────────────────────────────────────────────────

    def _apply_preset(self, val):
        for v, b in self.preset_buttons.items():
            b.configure(bg=C["accent"] if v == val else C["panel"])

        today = date.today()
        if val == "all":
            self.start_date, self.end_date = None, None
            self.range_label.config(text="Showing: All Time")
        elif val == "month":
            self.start_date = today.replace(day=1)
            self.end_date = today
            self.range_label.config(text=f"Showing: {self.start_date} to {self.end_date} (This Month)")
        else:  # integer days
            self.start_date = today - pd.Timedelta(days=val)
            self.start_date = self.start_date.date() if hasattr(self.start_date, 'date') else self.start_date
            self.end_date = today
            self.range_label.config(text=f"Showing: Last {val} Days ({self.start_date} to {self.end_date})")

        self.start_var.set(str(self.start_date) if self.start_date else "")
        self.end_var.set(str(self.end_date) if self.end_date else "")
        self._refresh_chart()

    def _apply_custom_range(self):
        for b in self.preset_buttons.values():
            b.configure(bg=C["panel"])
        s, e = self.start_var.get().strip(), self.end_var.get().strip()
        try:
            self.start_date = pd.to_datetime(s).date() if s else None
            self.end_date = pd.to_datetime(e).date() if e else None
        except Exception:
            messagebox.showerror("Invalid Date", "Use format YYYY-MM-DD for both dates.")
            return
        label = f"Showing: {self.start_date or 'Start'} to {self.end_date or 'Today'}"
        self.range_label.config(text=label)
        self._refresh_chart()

    def _filter_by_date(self, df, date_col='date'):
        """Apply self.start_date / self.end_date to a DataFrame."""
        if df is None or df.empty:
            return df
        out = df.copy()
        if not pd.api.types.is_datetime64_any_dtype(out[date_col]):
            out[date_col] = pd.to_datetime(out[date_col])
        if self.start_date:
            out = out[out[date_col] >= pd.Timestamp(self.start_date)]
        if self.end_date:
            out = out[out[date_col] <= pd.Timestamp(self.end_date)]
        return out

    # ── Chart selection ─────────────────────────────────────────────────────

    def _select_chart(self, chart_type):
        self.active_chart = chart_type
        for key, b in self.chart_buttons.items():
            b.configure(bg=C["accent"] if key == chart_type else C["panel"])
        self._refresh_chart()

    def _refresh_chart(self):
        for key, b in self.chart_buttons.items():
            if key == self.active_chart:
                b.configure(bg=C["accent"])
        self._show_chart(self.active_chart)

    def _show_chart(self, chart_type):
        uid = self.uid()
        if not uid:
            return

        fig = self._make_figure(uid, chart_type)
        if self.canvas_widget:
            self.canvas_widget.destroy()
            self.canvas_widget = None

        if fig is None:
            tk.Label(self.chart_area, text="📭  No data in this date range.",
                     bg=C["card"], fg=C["subtext"], font=FONTS["heading"]).pack(expand=True)
            return

        canvas = FigureCanvasTkAgg(fig, master=self.chart_area)
        canvas.draw()
        self.canvas_widget = canvas.get_tk_widget()
        self.canvas_widget.pack(fill="both", expand=True, padx=8, pady=8)
        plt.close(fig)

    def _make_figure(self, uid, chart_type):
        bg, panel = C["bg"], C["card"]

        # clear any leftover "no data" label
        for w in self.chart_area.winfo_children():
            if isinstance(w, tk.Label):
                w.destroy()

        def style_ax(ax):
            ax.set_facecolor(panel)
            ax.tick_params(colors=C["subtext"])
            for spine in ax.spines.values():
                spine.set_edgecolor(C["border"])
            ax.title.set_color(C["text"])
            ax.xaxis.label.set_color(C["subtext"])
            ax.yaxis.label.set_color(C["subtext"])

        if chart_type == "weight":
            result = weight_summary(uid)
            if not result:
                return None
            df, _ = result
            df = self._filter_by_date(df)
            if df.empty:
                return None
            df = df.copy()
            df['7d_avg'] = df['weight_kg'].rolling(window=7, min_periods=1).mean()

            fig, ax = plt.subplots(figsize=(10, 4.5))
            fig.patch.set_facecolor(bg)
            style_ax(ax)
            ax.plot(df['date'], df['weight_kg'], color=C["accent"], linewidth=2, marker='o', markersize=3)
            ax.plot(df['date'], df['7d_avg'], color=C["accent2"], linewidth=1.5, linestyle='--', label='7-day avg')
            ax.fill_between(df['date'], df['weight_kg'], alpha=0.1, color=C["accent"])
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
            ax.set_title(f"Weight Progress  ({len(df)} entries)")
            ax.legend(facecolor=panel, labelcolor=C["text"])
            plt.tight_layout()
            return fig

        elif chart_type == "bmi":
            df = bmi_analysis(uid)
            if df is None or df.empty:
                return None
            df = self._filter_by_date(df)
            if df.empty:
                return None
            fig, ax = plt.subplots(figsize=(10, 4.5))
            fig.patch.set_facecolor(bg)
            style_ax(ax)
            ax.plot(df['date'], df['bmi'], color=C["accent3"], linewidth=2)
            for lo, hi, lbl, col in [(0,18.5,"Underweight",C["accent2"]),(18.5,25,"Normal",C["green"]),(25,30,"Overweight",C["accent3"]),(30,45,"Obese",C["red"])]:
                ax.axhspan(lo, hi, alpha=0.08, color=col, label=lbl)
            ax.set_ylim(10, 45)
            ax.set_title(f"BMI Trend  ({len(df)} entries)")
            ax.legend(facecolor=panel, labelcolor=C["text"])
            ax.xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
            plt.tight_layout()
            return fig

        elif chart_type == "workout":
            df = load_table("workout_logs", uid)
            df = self._filter_by_date(df)
            if df.empty:
                return None

            by_type = df.groupby('workout_type').agg(
                sessions=('id', 'count'),
                total_mins=('duration_mins', 'sum'),
                total_calories=('calories_burned', 'sum')
            ).reset_index()
            df['week'] = df['date'].dt.to_period('W').astype(str)
            weekly = df.groupby('week').agg(
                total_calories=('calories_burned', 'sum')
            ).reset_index()

            fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
            fig.patch.set_facecolor(bg)
            for ax in axes:
                style_ax(ax)
            colors = [C["accent"], C["accent2"], C["accent3"], C["green"], C["red"]]
            axes[0].pie(by_type['sessions'], labels=by_type['workout_type'],
                        colors=colors[:len(by_type)], autopct='%1.0f%%',
                        textprops={'color': C["text"]},
                        wedgeprops={'edgecolor': bg, 'linewidth': 2})
            axes[0].set_title(f"Workout Types  ({len(df)} sessions)")
            axes[1].bar(weekly['week'], weekly['total_calories'],
                        color=C["accent2"], edgecolor=bg)
            axes[1].set_title("Weekly Calories Burned")
            plt.setp(axes[1].xaxis.get_majorticklabels(), rotation=30, ha='right')
            plt.tight_layout()
            return fig

        elif chart_type == "nutrition":
            df = load_table("nutrition_logs", uid)
            df = self._filter_by_date(df)
            if df.empty:
                return None

            daily = df.groupby('date').agg(
                total_calories=('calories', 'sum'),
                total_protein=('protein_g', 'sum'),
                total_carbs=('carbs_g', 'sum'),
                total_fat=('fat_g', 'sum'),
            ).reset_index()

            fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
            fig.patch.set_facecolor(bg)
            for ax in axes:
                style_ax(ax)
            axes[0].fill_between(daily['date'], daily['total_calories'], alpha=0.3, color=C["accent3"])
            axes[0].plot(daily['date'], daily['total_calories'], color=C["accent3"], linewidth=2)
            axes[0].axhline(daily['total_calories'].mean(), color=C["red"], linestyle='--')
            axes[0].set_title(f"Daily Calories  ({len(daily)} days)")
            axes[0].xaxis.set_major_formatter(mdates.DateFormatter('%d %b'))
            macros = ['Protein', 'Carbs', 'Fat']
            vals = [daily['total_protein'].mean(), daily['total_carbs'].mean(), daily['total_fat'].mean()]
            macro_cols = [C["green"], C["accent2"], C["accent3"]]
            axes[1].bar(macros, vals, color=macro_cols, edgecolor=bg)
            axes[1].set_title("Average Daily Macros (g)")
            plt.tight_layout()
            return fig

        elif chart_type == "goals":
            # Goals aren't date-filtered (they're targets, not time series)
            gdf = goal_progress(uid)
            if gdf is None or gdf.empty:
                return None
            gdf = gdf.copy()
            gdf['pct'] = gdf['Progress'].str.replace('%', '').astype(float).clip(0, 100)
            fig, ax = plt.subplots(figsize=(8, max(3, len(gdf) * 1.2)))
            fig.patch.set_facecolor(bg)
            style_ax(ax)
            colors = [C["green"] if p >= 100 else C["accent2"] if p >= 50 else C["accent3"] for p in gdf['pct']]
            ax.barh(gdf['Goal'], gdf['pct'], color=colors, edgecolor=bg, height=0.5)
            ax.axvline(100, color=C["subtext"], linestyle='--')
            ax.set_xlim(0, 115)
            ax.set_title("Goal Progress (%)  — not affected by date range")
            for i, (_, row) in enumerate(gdf.iterrows()):
                ax.text(row['pct'] + 2, i, row['Progress'], va='center', color=C["text"], fontsize=9)
            plt.tight_layout()
            return fig

        return None

    def on_show(self):
        self._refresh_chart()


# ─── USERS PAGE ───────────────────────────────────────────────────────────────

class UsersPage(BasePage):
    PAGE_NAME = "users"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.page_header("User Management", "Create and manage fitness profiles")
        self._build()

    def _build(self):
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=28)

        form = card_frame(body, padx=20, pady=16)
        form.pack(fill="x", pady=(0, 16))
        styled_label(form, "Create New User", "heading").grid(row=0, column=0, columnspan=10, sticky="w", pady=(0, 10))

        fields = [("Name", ""), ("Age", ""), ("Gender", "Male"), ("Height (cm)", "")]
        self.u_entries = {}
        for i, (lbl, dflt) in enumerate(fields):
            tk.Label(form, text=lbl, bg=C["card"], fg=C["subtext"], font=FONTS["small"]).grid(row=1, column=i*2, sticky="w", padx=(0, 4))
            var = tk.StringVar(value=dflt)
            styled_entry(form, textvariable=var, width=14).grid(row=1, column=i*2+1, padx=(0, 16))
            self.u_entries[lbl] = var
        styled_button(form, "➕  Create User", self._create_user).grid(row=1, column=len(fields)*2, padx=8)

        tbl = card_frame(body)
        tbl.pack(fill="both", expand=True)
        styled_label(tbl, "All Users", "heading").pack(anchor="w", padx=16, pady=(12, 6))

        cols = ("ID", "Name", "Age", "Gender", "Height (cm)", "Created")
        frame = tk.Frame(tbl, bg=C["card"])
        frame.pack(fill="both", expand=True, padx=16)
        self.u_tree = ttk.Treeview(frame, columns=cols, show="headings",
                                    style="Dark.Treeview", selectmode="browse")
        widths = {"ID": 50, "Name": 160, "Age": 60, "Gender": 80, "Height (cm)": 100, "Created": 120}
        for col in cols:
            self.u_tree.heading(col, text=col)
            self.u_tree.column(col, width=widths.get(col, 100))
        sb = ttk.Scrollbar(frame, orient="vertical", command=self.u_tree.yview)
        self.u_tree.configure(yscrollcommand=sb.set)
        self.u_tree.pack(side="left", fill="both", expand=True)
        sb.pack(side="right", fill="y")

        btn_row = tk.Frame(tbl, bg=C["card"])
        btn_row.pack(fill="x", padx=16, pady=8)
        styled_button(btn_row, "🗑  Delete User + All Data", self._delete_user, color=C["red"], small=True).pack(side="left")
        styled_button(btn_row, "🔄 Refresh", self.refresh, color=C["border"], small=True).pack(side="left", padx=8)

        tk.Label(tbl, text="⚠️  Deleting a user permanently removes ALL their logs and goals.",
                 bg=C["card"], fg=C["accent3"], font=FONTS["small"]).pack(anchor="w", padx=16, pady=(0, 8))

    def _create_user(self):
        try:
            name = self.u_entries["Name"].get().strip()
            age = int(self.u_entries["Age"].get())
            gender = self.u_entries["Gender"].get()
            height = float(self.u_entries["Height (cm)"].get())
            if not name:
                raise ValueError
            create_user(name, age, gender, height)
            self.app.refresh_user_list()
            self.refresh()
            messagebox.showinfo("Created", f"✅ User '{name}' created!")
        except ValueError:
            messagebox.showerror("Error", "Fill in all fields correctly.")

    def _delete_user(self):
        sel = self.u_tree.selection()
        if not sel:
            messagebox.showwarning("Nothing selected", "Select a user to delete.")
            return
        row = self.u_tree.item(sel[0])["values"]
        if messagebox.askyesno("⚠️ Confirm Delete",
                                f"Permanently delete '{row[1]}' and ALL their data?\n\nThis cannot be undone."):
            delete_user(row[0])
            self.app.refresh_user_list()
            self.refresh()
            messagebox.showinfo("Deleted", f"User '{row[1]}' and all their data deleted.")

    def on_show(self):
        self.refresh()

    def refresh(self):
        self.u_tree.delete(*self.u_tree.get_children())
        conn = sqlite3.connect(DB_NAME)
        rows = conn.execute("SELECT id, name, age, gender, height_cm, created_at FROM users ORDER BY id").fetchall()
        conn.close()
        for r in rows:
            self.u_tree.insert("", "end", values=r)


# ─── SEARCH & RETRIEVE PAGE ───────────────────────────────────────────────────

class SearchPage(BasePage):
    PAGE_NAME = "search"

    def __init__(self, parent, app):
        super().__init__(parent, app)
        self.page_header("Search & Retrieve", "Query your data with filters, date ranges, and keywords")
        self._build()

    def _build(self):
        body = tk.Frame(self, bg=C["bg"])
        body.pack(fill="both", expand=True, padx=28)

        # ── Query selector row ──────────────────────────────────────────────
        ctrl = card_frame(body, padx=16, pady=14)
        ctrl.pack(fill="x", pady=(0, 12))

        styled_label(ctrl, "Query Type:", "body").grid(row=0, column=0, sticky="w", padx=(0, 10))

        self.query_var = tk.StringVar(value="Weight — Last N days")
        queries = [
            "Weight — Last N days",
            "Weight — Date range",
            "Weight — Above / Below threshold",
            "Weight — Monthly averages",
            "Workouts — By type",
            "Workouts — Last N days",
            "Workouts — Above duration",
            "Workouts — Top calorie burners",
            "Workouts — Stats by type",
            "Nutrition — By date",
            "Nutrition — Last N days",
            "Nutrition — High calorie days",
            "Nutrition — Low calorie days",
            "Nutrition — Daily totals",
            "Calorie balance (in vs out)",
            "Active vs Rest days",
            "Best workout day",
            "Workout streak",
            "Upcoming goal deadlines",
            "Search notes (keyword)",
            "Full day summary",
        ]
        self.query_combo = ttk.Combobox(ctrl, textvariable=self.query_var,
                                         values=queries, state="readonly", width=34)
        self.query_combo.grid(row=0, column=1, padx=(0, 16))
        self.query_combo.bind("<<ComboboxSelected>>", self._on_query_change)

        # Dynamic param inputs
        self.p1_label = tk.Label(ctrl, text="", bg=C["card"], fg=C["subtext"], font=FONTS["small"])
        self.p1_label.grid(row=0, column=2, sticky="w", padx=(0, 4))
        self.p1_var = tk.StringVar()
        self.p1_entry = styled_entry(ctrl, textvariable=self.p1_var, width=14)
        self.p1_entry.grid(row=0, column=3, padx=(0, 12))

        self.p2_label = tk.Label(ctrl, text="", bg=C["card"], fg=C["subtext"], font=FONTS["small"])
        self.p2_label.grid(row=0, column=4, sticky="w", padx=(0, 4))
        self.p2_var = tk.StringVar()
        self.p2_entry = styled_entry(ctrl, textvariable=self.p2_var, width=14)
        self.p2_entry.grid(row=0, column=5, padx=(0, 12))

        styled_button(ctrl, "🔍  Run Query", self._run_query).grid(row=0, column=6, padx=(4, 0))

        # ── Results area ────────────────────────────────────────────────────
        results_frame = card_frame(body)
        results_frame.pack(fill="both", expand=True)

        # Result label
        self.result_label = styled_label(results_frame, "Results will appear here", "heading")
        self.result_label.pack(anchor="w", padx=16, pady=(12, 6))

        # Treeview
        self.tree_frame = tk.Frame(results_frame, bg=C["card"])
        self.tree_frame.pack(fill="both", expand=True, padx=16, pady=(0, 8))

        self.result_tree = None
        self.result_sb   = None

        # Export button
        btn_row = tk.Frame(results_frame, bg=C["card"])
        btn_row.pack(fill="x", padx=16, pady=8)
        styled_button(btn_row, "💾  Export to CSV", self._export_csv, color=C["green"], small=True).pack(side="left")
        self.row_count_label = tk.Label(btn_row, text="", bg=C["card"],
                                         fg=C["subtext"], font=FONTS["small"])
        self.row_count_label.pack(side="left", padx=12)

        self._current_df = None
        self._on_query_change()   # set initial param labels

    def _on_query_change(self, event=None):
        q = self.query_var.get()
        # Reset
        self.p1_label.config(text="")
        self.p2_label.config(text="")
        self.p1_var.set("")
        self.p2_var.set("")

        presets = {
            "Weight — Last N days":           ("Days back", "7",  "",             ""),
            "Weight — Date range":            ("Start date", "",  "End date",     ""),
            "Weight — Above / Below threshold":("Threshold kg","80","Above/Below","above"),
            "Weight — Monthly averages":      ("",           "",  "",             ""),
            "Workouts — By type":             ("Type", "Running", "",             ""),
            "Workouts — Last N days":         ("Days back","7",   "",             ""),
            "Workouts — Above duration":      ("Min mins",  "30", "",             ""),
            "Workouts — Top calorie burners": ("Top N",     "5",  "",             ""),
            "Workouts — Stats by type":       ("",           "",  "",             ""),
            "Nutrition — By date":            ("Date (YYYY-MM-DD)", str(date.today()), "", ""),
            "Nutrition — Last N days":        ("Days back",  "7", "",             ""),
            "Nutrition — High calorie days":  ("Min kcal", "2000","",             ""),
            "Nutrition — Low calorie days":   ("Max kcal", "1200","",             ""),
            "Nutrition — Daily totals":       ("",           "",  "",             ""),
            "Calorie balance (in vs out)":    ("",           "",  "",             ""),
            "Active vs Rest days":            ("",           "",  "",             ""),
            "Best workout day":               ("",           "",  "",             ""),
            "Workout streak":                 ("",           "",  "",             ""),
            "Upcoming goal deadlines":        ("Within days","30","",             ""),
            "Search notes (keyword)":         ("Keyword",   "",   "",             ""),
            "Full day summary":               ("Date (YYYY-MM-DD)", str(date.today()), "", ""),
        }
        if q in presets:
            l1, v1, l2, v2 = presets[q]
            self.p1_label.config(text=l1)
            self.p1_var.set(v1)
            self.p2_label.config(text=l2)
            self.p2_var.set(v2)

    def _run_query(self):
        uid = self.uid()
        if not uid:
            messagebox.showwarning("No user", "Select a user first.")
            return

        q  = self.query_var.get()
        p1 = self.p1_var.get().strip()
        p2 = self.p2_var.get().strip()

        try:
            df = self._execute_query(uid, q, p1, p2)
        except Exception as e:
            messagebox.showerror("Query Error", str(e))
            return

        if df is None or df.empty:
            self.result_label.config(text=f"{q}  —  no results")
            self.row_count_label.config(text="0 rows")
            self._clear_tree()
            self._current_df = None
            return

        self.result_label.config(text=q)
        self.row_count_label.config(text=f"{len(df)} row(s)")
        self._current_df = df
        self._populate_tree(df)

    def _execute_query(self, uid, q, p1, p2):
        today = str(date.today())

        if q == "Weight — Last N days":
            return get_weight_last_n_days(uid, int(p1 or 7))

        elif q == "Weight — Date range":
            if not p1 or not p2:
                raise ValueError("Enter both start and end dates (YYYY-MM-DD).")
            return get_weight_range(uid, p1, p2)

        elif q == "Weight — Above / Below threshold":
            t = float(p1 or 80)
            if (p2 or "above").lower() == "above":
                return get_weight_above(uid, t)
            else:
                return get_weight_below(uid, t)

        elif q == "Weight — Monthly averages":
            return get_weight_monthly_avg(uid)

        elif q == "Workouts — By type":
            return get_workouts_by_type(uid, p1 or "Running")

        elif q == "Workouts — Last N days":
            return get_workouts_last_n_days(uid, int(p1 or 7))

        elif q == "Workouts — Above duration":
            return get_workouts_above_duration(uid, int(p1 or 30))

        elif q == "Workouts — Top calorie burners":
            return get_top_calorie_workouts(uid, int(p1 or 5))

        elif q == "Workouts — Stats by type":
            return get_workout_stats_by_type(uid)

        elif q == "Nutrition — By date":
            return get_nutrition_by_date(uid, p1 or today)

        elif q == "Nutrition — Last N days":
            return get_nutrition_last_n_days(uid, int(p1 or 7))

        elif q == "Nutrition — High calorie days":
            return get_high_calorie_days(uid, float(p1 or 2000))

        elif q == "Nutrition — Low calorie days":
            return get_low_calorie_days(uid, float(p1 or 1200))

        elif q == "Nutrition — Daily totals":
            return get_daily_nutrition_totals(uid)

        elif q == "Calorie balance (in vs out)":
            return get_calorie_balance_by_day(uid)

        elif q == "Active vs Rest days":
            return get_active_rest_days(uid)

        elif q == "Best workout day":
            return get_best_workout_day(uid)

        elif q == "Workout streak":
            streak = get_workout_streak(uid)
            import pandas as pd
            return pd.DataFrame([{"Current streak (days)": streak}])

        elif q == "Upcoming goal deadlines":
            return get_upcoming_goal_deadlines(uid, int(p1 or 30))

        elif q == "Search notes (keyword)":
            if not p1:
                raise ValueError("Enter a keyword to search.")
            results = search_notes(uid, p1)
            # Combine all tables
            import pandas as pd
            frames = []
            for table, df in results.items():
                if not df.empty:
                    df = df.copy()
                    df.insert(0, 'source', table)
                    frames.append(df)
            return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

        elif q == "Full day summary":
            day = p1 or today
            summary = get_full_day_summary(uid, day)
            import pandas as pd
            frames = []
            for key, df in summary.items():
                if not df.empty:
                    df = df.copy()
                    df.insert(0, 'section', key)
                    frames.append(df)
            return pd.concat(frames, ignore_index=True) if frames else pd.DataFrame()

        return None

    def _clear_tree(self):
        if self.result_tree:
            self.result_tree.destroy()
            self.result_tree = None
        if self.result_sb:
            self.result_sb.destroy()
            self.result_sb = None

    def _populate_tree(self, df):
        self._clear_tree()
        cols = list(df.columns)

        self.result_tree = ttk.Treeview(self.tree_frame, columns=cols,
                                         show="headings", style="Dark.Treeview",
                                         selectmode="browse")
        for col in cols:
            w = max(90, min(200, len(col) * 11 + 20))
            self.result_tree.heading(col, text=col)
            self.result_tree.column(col, width=w, minwidth=60)

        for _, row in df.iterrows():
            vals = []
            for v in row:
                if hasattr(v, 'date'):
                    vals.append(str(v.date()))
                elif isinstance(v, float):
                    vals.append(f"{v:.1f}")
                else:
                    vals.append(str(v) if v is not None else "")
            self.result_tree.insert("", "end", values=vals)

        self.result_sb = ttk.Scrollbar(self.tree_frame, orient="vertical",
                                        command=self.result_tree.yview)
        self.result_tree.configure(yscrollcommand=self.result_sb.set)
        self.result_tree.pack(side="left", fill="both", expand=True)
        self.result_sb.pack(side="right", fill="y")

        # Add horizontal scrollbar
        hsb = ttk.Scrollbar(self.tree_frame, orient="horizontal",
                             command=self.result_tree.xview)
        self.result_tree.configure(xscrollcommand=hsb.set)

    def _export_csv(self):
        if self._current_df is None or self._current_df.empty:
            messagebox.showwarning("No data", "Run a query first.")
            return
        filename = f"query_export_{date.today()}.csv"
        self._current_df.to_csv(filename, index=False)
        messagebox.showinfo("Exported", f"✅ Saved as {filename}")

    def on_show(self):
        pass


# ─── ENTRY POINT ──────────────────────────────────────────────────────────────

if __name__ == "__main__":
    app = FitnessApp()
    app.mainloop()
