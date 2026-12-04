"""Agent Loop & Intelligence Modules for Homelander"""

import json as _json
import re as _re
import sqlite3
from datetime import datetime, timedelta
from typing import Optional, Dict, List, Tuple

# ─── LANGCHAIN-STYLE AGENT LOOP ───

class AgentStep:
    """Represents one step in the agent's reasoning loop"""
    def __init__(self, thought: str, tool_used: str, tool_input: str, observation: str):
        self.thought = thought
        self.tool_used = tool_used
        self.tool_input = tool_input
        self.observation = observation
        self.timestamp = datetime.now().isoformat()


class AgentLoop:
    """Multi-step agent loop with tool calling"""

    def __init__(self, llm_func, tools: dict):
        self.llm_func = llm_func
        self.tools = tools  # Dict of tool_name -> tool_function
        self.max_steps = 5

    def run(self, user_prompt: str, context: dict = None) -> str:
        """Run the agent loop: think -> act -> observe -> repeat"""
        history = []
        max_steps = self.max_steps

        for step_num in range(max_steps):
            # Step 1: Think - decide what to do
            thought = self._decide_next_action(user_prompt, history)

            # Check if we're done
            if thought.startswith("FINAL:"):
                return thought.replace("FINAL: ", "")

            # Step 2: Act - call tool if needed
            tool_call = self._parse_tool_call(thought)
            if tool_call:
                tool_name = tool_call["tool"]
                tool_input = tool_call["input"]

                if tool_name in self.tools:
                    try:
                        tool_result = self.tools[tool_name](tool_input)
                        observation = f"Tool {tool_name} returned: {tool_result}"
                    except Exception as e:
                        observation = f"Tool {tool_name} error: {str(e)}"
                else:
                    observation = f"Unknown tool: {tool_name}"

                # Step 3: Observe - record result
                history.append(AgentStep(thought, tool_name, tool_input, observation))
            else:
                # No tool needed, just answer
                return thought

        # If we've used all steps, give best answer
        return "I wasn't able to fully answer your question. Could you please clarify what you need?"

    def _decide_next_action(self, user_prompt: str, history: list) -> str:
        """Let the LLM decide what to do next"""
        context = ""
        if history:
            context = "\n".join([f"Step {i+1}: {h.thought}\nResult: {h.observation}" for i, h in enumerate(history)])

        prompt = f"""You are a financial assistant agent for Tbilisi households.
Available tools:
- find_cheapest_product: Search for cheapest product on gamige.com. Input: product name
- add_expense: Add expense to budget. Input: product name, amount, date
- search_expenses: Search user's past expenses. Input: category or description
- get_budget_summary: Get current budget status
- calculate_savings: Calculate savings goal. Input: target amount, monthly saving, annual rate %
- loan_payment: Calculate loan payments. Input: principal, annual rate (%), years

User question: "{user_prompt}"

Previous actions:
{context if context else 'None yet'}

Decide: Do you need to call a tool? If yes, respond with:
TOOL: tool_name|product_or_amount
Or if you have enough info, answer directly:
FINAL: your answer

Only call ONE tool at a time."""

        resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {st.session_state.openrouter_key}", "Content-Type": "application/json"},
            json={"model": "openrouter/free", "messages": [{"role": "user", "content": prompt}], "temperature": 0.3},
            timeout=15
        )
        return resp.json()["choices"][0]["message"]["content"].strip()

    def _parse_tool_call(self, text: str) -> dict:
        """Parse tool call from LLM response"""
        if text.startswith("TOOL:"):
            parts = text[5:].strip().split("|", 1)
            if len(parts) == 2:
                return {"tool": parts[0].strip(), "input": parts[1].strip()}
        return None


# ─── Georgian Context Database ───
GEORGIAN_BANKS = {
    "Bank of Georgia": {
        "cashback": {"groceries": 1.0, "utilities": 0.5, "fuel": 0.5},
        "fee_free_transactions": 5,
        "notes": "Most popular bank in Georgia, many ATMs"
    },
    "TBC Bank": {
        "cashback": {"groceries": 1.0, "utilities": 0.5, "fuel": 0.5},
        "fee_free_transactions": 5,
        "notes": "Popular bank with good mobile app"
    },
    "Liberty Bank": {
        "cashback": {"groceries": 2.0, "utilities": 1.0, "fuel": 1.0},
        "fee_free_transactions": 10,
        "notes": "Higher cashback rates, good for families"
    },
    "Bank of Georgia (VOA)": {
        "cashback": {"groceries": 1.5, "utilities": 1.0, "fuel": 1.0},
        "fee_free_transactions": 10,
        "notes": "Good for international transfers"
    }
}

GEORGIAN_STORES = {
    "Carrefour": "Supermarket chain",
    "Goodwill": "Supermarket chain",
    "Magniti": "Local supermarket chain",
    "Agrohub": "Organic & local products",
    "SPAR": "International supermarket",
    "Goodwill": "Budget supermarket",
    "2 Nabiji": "Convenience stores"
}

# ─── Price History Storage ───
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


def record_price_history(conn, user_id: int, product_name: str, store: str, price: float):
    """Record a price observation for history tracking"""
    _ensure_price_history_table(conn)
    c = conn.cursor()
    c.execute(
        "INSERT INTO price_history (user_id, product_name, store, price, recorded_at) VALUES (?, ?, ?, ?, ?)",
        (user_id, product_name, store, price, datetime.now().isoformat())
    )
    conn.commit()


def get_price_history(conn, user_id: int, product_name: str = None, days: int = 30):
    """Get price history for a product"""
    _ensure_price_history_table(conn)
    c = conn.cursor()
    from_date = (datetime.now() - timedelta(days=days)).isoformat()
    if product_name:
        c.execute("SELECT product_name, store, price, recorded_at FROM price_history WHERE user_id=? AND product_name LIKE ? AND recorded_at >= ? ORDER BY recorded_at DESC",
                 (user_id, f"%{product_name}%", from_date))
    else:
        c.execute("SELECT product_name, store, price, recorded_at FROM price_history WHERE user_id=? AND recorded_at >= ? ORDER BY recorded_at DESC LIMIT 50",
                 (user_id, from_date))
    return [{"product": r[0], "store": r[1], "price": r[2], "date": r[3]} for r in c.fetchall()]


def check_price_drop(conn, user_id: int, product_name: str, current_price: float, threshold_pct: float = 10.0) -> str:
    """Check if price has dropped significantly"""
    _ensure_price_history_table(conn)
    c = conn.cursor()
    c.execute("SELECT price FROM price_history WHERE user_id=? AND product_name LIKE ? ORDER BY recorded_at DESC LIMIT 5",
             (user_id, f"%{product_name}%"))
    rows = c.fetchall()

    if len(rows) < 2:
        return None

    recent_prices = [r[2] for r in rows[:3]]
    avg_price = sum(recent_prices) / len(recent_prices)

    if current_price < avg_price * (1 - threshold_pct/100):
        drop_pct = ((avg_price - current_price) / avg_price) * 100
        return f"📉 Price dropped {drop_pct:.1f}%! Was {avg_price:.2f}₾, now {current_price}₾"
    return None


def track_price(conn, user_id: int, product_name: str, store: str, price: float):
    """Track price and check for drops"""
    record_price_history(conn, user_id, product_name, store, price)
    alert = check_price_drop(conn, user_id, product_name, price)
    return alert


# ─── Anomaly Detection ───
def detect_anomalies(expenses: list, threshold_multiplier: float = 2.0):
    """Flag expenses that are unusually high compared to average"""
    if not expenses or len(expenses) < 5:
        return []

    import statistics
    amounts = [e["amount"] for e in expenses]
    avg = statistics.mean(amounts)
    std_dev = statistics.stdev(amounts) if len(amounts) > 1 else 0

    anomalies = []
    for e in expenses:
        if e["amount"] > avg + threshold_multiplier * std_dev:
            anomalies.append({
                "date": e["date"],
                "category": e["category"],
                "amount": e["amount"],
                "avg": round(avg, 2),
                "reason": f"{e['amount']:.2f}₾ is {((e['amount']/avg)-1)*100:.0f}% above your average ({avg:.2f}₾)"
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
    """Return categories over budget"""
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
                "over_by": round(spent - limit, 2)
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