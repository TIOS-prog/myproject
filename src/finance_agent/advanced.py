"""Advanced financial features for Homelander: savings goals, debt, forecasts, currency, price history."""

import sqlite3
from dataclasses import dataclass, asdict, field
from datetime import datetime, date
from typing import Optional
import requests


# ─── Savings Goals ───
@dataclass
class SavingsGoal:
    id: Optional[int]
    user_id: int
    name: str
    target_amount: float
    current_amount: float = 0.0
    monthly_contribution: float = 0.0
    deadline: Optional[str] = None  # YYYY-MM-DD
    created_at: str = ""

    def progress_pct(self) -> float:
        if self.target_amount <= 0:
            return 0.0
        return min(100.0, (self.current_amount / self.target_amount) * 100)

    def remaining(self) -> float:
        return max(0.0, self.target_amount - self.current_amount)

    def months_to_goal(self) -> Optional[int]:
        if self.monthly_contribution <= 0:
            return None
        import math
        return math.ceil(self.remaining() / self.monthly_contribution)

    def to_dict(self):
        return asdict(self)


def _ensure_goals_table(conn):
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS savings_goals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            target_amount REAL NOT NULL,
            current_amount REAL DEFAULT 0,
            monthly_contribution REAL DEFAULT 0,
            deadline TEXT,
            created_at TEXT
        )
    """)
    conn.commit()


def create_goal(conn, user_id, name, target, monthly=0.0, deadline=None):
    _ensure_goals_table(conn)
    c = conn.cursor()
    c.execute(
        "INSERT INTO savings_goals (user_id, name, target_amount, current_amount, monthly_contribution, deadline, created_at) VALUES (?,?,?,?,?,?,?)",
        (user_id, name, target, 0.0, monthly, deadline, datetime.now().isoformat()),
    )
    conn.commit()
    return c.lastrowid


def get_goals(conn, user_id):
    _ensure_goals_table(conn)
    c = conn.cursor()
    c.execute("SELECT id, user_id, name, target_amount, current_amount, monthly_contribution, deadline, created_at FROM savings_goals WHERE user_id=? ORDER BY id", (user_id,))
    return [
        SavingsGoal(r[0], r[1], r[2], r[3], r[4], r[5], r[6], r[7])
        for r in c.fetchall()
    ]


def contribute_to_goal(conn, goal_id, amount):
    c = conn.cursor()
    c.execute("UPDATE savings_goals SET current_amount = current_amount + ? WHERE id=?", (amount, goal_id))
    conn.commit()


def delete_goal(conn, goal_id):
    c = conn.cursor()
    c.execute("DELETE FROM savings_goals WHERE id=?", (goal_id,))
    conn.commit()


# ─── Month-over-Month Comparison ───
def month_over_month(expenses):
    """Compare current month vs previous month. Returns dict or None."""
    if not expenses:
        return None
    import pandas as pd
    df = pd.DataFrame(expenses)
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M")

    monthly = df.groupby("month")["amount"].sum().sort_index()
    if len(monthly) < 2:
        return None

    current = monthly.iloc[-1]
    previous = monthly.iloc[-2]
    diff = current - previous
    pct = (diff / previous * 100) if previous > 0 else 0.0

    return {
        "current_month": str(monthly.index[-1]),
        "previous_month": str(monthly.index[-2]),
        "current_total": round(float(current), 2),
        "previous_total": round(float(previous), 2),
        "difference": round(float(diff), 2),
        "percent_change": round(float(pct), 1),
        "direction": "up" if diff > 0 else "down" if diff < 0 else "same",
    }


# ─── Spending Forecast ───
def spending_forecast(expenses, budget_remaining, days_in_month=None):
    """Forecast when budget will be exhausted based on current pace."""
    if not expenses:
        return None
    import pandas as pd
    df = pd.DataFrame(expenses)
    df["date"] = pd.to_datetime(df["date"])
    today = datetime.now().date()

    # Spending so far this month
    month_spending = df[df["date"].dt.to_period("M") == today.strftime("%Y-%m")]
    if len(month_spending) == 0:
        return None

    total_spent = month_spending["amount"].sum()
    days_elapsed = max(1, today.day)
    daily_rate = total_spent / days_elapsed

    if days_in_month is None:
        days_in_month = cal.monthrange(today.year, today.month)[1] if 'cal' in dir() else 30

    days_remaining = max(0, days_in_month - days_elapsed)
    projected_total = total_spent + (daily_rate * days_remaining)

    return {
        "total_spent_so_far": round(float(total_spent), 2),
        "daily_rate": round(float(daily_rate), 2),
        "days_elapsed": days_elapsed,
        "days_remaining": days_remaining,
        "projected_month_total": round(float(projected_total), 2),
        "budget_remaining": round(float(budget_remaining), 2),
        "will_exceed_budget": projected_total > budget_remaining,
        "days_until_budget_exhausted": int(budget_remaining / daily_rate) if daily_rate > 0 else None,
    }


# ─── Currency Converter (approximate rates) ───
CURRENCY_RATES = {
    "GEL": 1.0,
    "USD": 2.70,   # 1 USD ≈ 2.70 GEL (approximate)
    "EUR": 2.95,   # 1 EUR ≈ 2.95 GEL (approximate)
}


def convert_currency(amount, from_cur, to_cur):
    """Convert between GEL, USD, EUR using approximate rates."""
    if from_cur not in CURRENCY_RATES or to_cur not in CURRENCY_RATES:
        return None
    gel_amount = amount * CURRENCY_RATES[from_cur]
    return round(gel_amount / CURRENCY_RATES[to_cur], 2)


# ─── Price History ───
def _ensure_price_history_table(conn):
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS price_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            product_name TEXT NOT NULL,
            store TEXT,
            price REAL NOT NULL,
            recorded_at TEXT
        )
    """)
    conn.commit()


def record_price(conn, user_id, product_name, store, price):
    _ensure_price_history_table(conn)
    c = conn.cursor()
    c.execute(
        "INSERT INTO price_history (user_id, product_name, store, price, recorded_at) VALUES (?,?,?,?,?)",
        (user_id, product_name, store, price, datetime.now().isoformat()),
    )
    conn.commit()


def get_price_history(conn, user_id, product_name=None):
    _ensure_price_history_table(conn)
    c = conn.cursor()
    if product_name:
        c.execute("SELECT product_name, store, price, recorded_at FROM price_history WHERE user_id=? AND product_name LIKE ? ORDER BY recorded_at DESC", (user_id, f"%{product_name}%"))
    else:
        c.execute("SELECT product_name, store, price, recorded_at FROM price_history WHERE user_id=? ORDER BY recorded_at DESC LIMIT 50", (user_id,))
    return [{"product": r[0], "store": r[1], "price": r[2], "date": r[3]} for r in c.fetchall()]


# ─── Expense Templates (Recurring) ───
def _ensure_templates_table(conn):
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS expense_templates (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            name TEXT NOT NULL,
            category TEXT,
            amount REAL,
            type TEXT DEFAULT 'fixed',
            frequency TEXT DEFAULT 'monthly'
        )
    """)
    conn.commit()


def create_template(conn, user_id, name, category, amount, exp_type="fixed", frequency="monthly"):
    _ensure_templates_table(conn)
    c = conn.cursor()
    c.execute(
        "INSERT INTO expense_templates (user_id, name, category, amount, type, frequency) VALUES (?,?,?,?,?,?)",
        (user_id, name, category, amount, exp_type, frequency),
    )
    conn.commit()
    return c.lastrowid


def get_templates(conn, user_id):
    _ensure_templates_table(conn)
    c = conn.cursor()
    c.execute("SELECT id, name, category, amount, type, frequency FROM expense_templates WHERE user_id=? ORDER BY name", (user_id,))
    return [{"id": r[0], "name": r[1], "category": r[2], "amount": r[3], "type": r[4], "frequency": r[5]} for r in c.fetchall()]


def apply_template(conn, template_id, user_id, exp_date):
    """Create an expense from a template."""
    c = conn.cursor()
    c.execute("SELECT name, category, amount, type FROM expense_templates WHERE id=? AND user_id=?", (template_id, user_id))
    row = c.fetchone()
    if not row:
        return None
    name, category, amount, exp_type = row
    c.execute(
        "INSERT INTO expenses (user_id, date, category, amount, description, type) VALUES (?,?,?,?,?,?)",
        (user_id, exp_date, category, amount, f"From template: {name}", exp_type),
    )
    conn.commit()
    return c.lastrowid


# ─── Anomaly Detection ───
def detect_anomalies(expenses, threshold_multiplier=2.0):
    """Flag unusual spending compared to average."""
    if not expenses or len(expenses) < 5:
        return []
    import pandas as pd
    import statistics
    df = pd.DataFrame(expenses)
    amounts = df["amount"].tolist()
    avg = statistics.mean(amounts)
    anomalies = []
    for e in expenses:
        if e["amount"] > avg * threshold_multiplier:
            anomalies.append({
                "date": e["date"],
                "category": e["category"],
                "amount": e["amount"],
                "reason": f"{e['amount']:.2f}₾ is {((e['amount']/avg)-1)*100:.0f}% above your average ({avg:.2f}₾)",
            })
    return anomalies


# ─── Category Budgets ───
def _ensure_category_budgets_table(conn):
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS category_budgets (
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            limit_amount REAL NOT NULL,
            PRIMARY KEY (user_id, category)
        )
    """)
    conn.commit()


def set_category_budget(conn, user_id, category, limit):
    _ensure_category_budgets_table(conn)
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO category_budgets (user_id, category, limit_amount) VALUES (?,?,?)",
        (user_id, category, limit),
    )
    conn.commit()


def get_category_budgets(conn, user_id):
    _ensure_category_budgets_table(conn)
    c = conn.cursor()
    c.execute("SELECT category, limit_amount FROM category_budgets WHERE user_id=?", (user_id,))
    return {r[0]: r[1] for r in c.fetchall()}


def check_category_budgets(conn, user_id, expenses):
    """Return categories over budget."""
    budgets = get_category_budgets(conn, user_id)
    if not budgets:
        return []
    spent_by_cat = {}
    for e in expenses:
        spent_by_cat[e["category"]] = spent_by_cat.get(e["category"], 0.0) + e["amount"]
    alerts = []
    for cat, limit in budgets.items():
        spent = spent_by_cat.get(cat, 0.0)
        if spent > limit:
            alerts.append({
                "category": cat,
                "limit": limit,
                "spent": round(spent, 2),
                "over_by": round(spent - limit, 2),
            })
    return alerts


# ─── CSV Import/Export ───
def export_expenses_csv(expenses, path="expenses_export.csv"):
    import csv
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["date", "category", "amount", "description", "type"])
        writer.writeheader()
        for e in expenses:
            writer.writerow({k: e.get(k, "") for k in ["date", "category", "amount", "description", "type"]})
    return path


def import_expenses_csv(conn, user_id, path):
    """Import expenses from CSV. Returns count imported."""
    import csv
    count = 0
    with open(path, "r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        c = conn.cursor()
        for row in reader:
            try:
                c.execute(
                    "INSERT INTO expenses (user_id, date, category, amount, description, type) VALUES (?,?,?,?,?,?)",
                    (user_id, row.get("date", ""), row.get("category", "Other"),
                     float(row.get("amount", 0)), row.get("description", ""), row.get("type", "fixed")),
                )
                count += 1
            except (ValueError, KeyError):
                continue
    conn.commit()
    return count