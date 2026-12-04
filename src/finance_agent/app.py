"""Homelander - AI Financial Assistant for Georgia Households."""

import base64
import calendar as cal
import hashlib
import json as _json
import os
import math
import re as _re
import sqlite3
import streamlit as st
from datetime import datetime, date
from typing import Optional

import requests
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd

# Add src to Python path
_src_dir = os.path.dirname(os.path.abspath(__file__))
_project_root = os.path.dirname(_src_dir)
import sys
sys.path.insert(0, _project_root)
sys.path.insert(0, _src_dir)

from finance_agent.scraper.gamige import GamigeScraper
from finance_agent.rag import WebRAG
from finance_agent.cashback_rag import CashbackRAG
from finance_agent.searxng_search import run_searxng_search_tool
from finance_agent.advanced import (
    SavingsGoal, create_goal, get_goals, contribute_to_goal, delete_goal,
    month_over_month, spending_forecast, convert_currency,
    record_price, get_price_history,
    create_template, get_templates, apply_template,
    detect_anomalies,
    set_category_budget, get_category_budgets, check_category_budgets,
    export_expenses_csv, import_expenses_csv,
)

# ─── Page config ───
st.set_page_config(page_title="Homelander", layout="wide",
                   page_icon="💰", initial_sidebar_state="collapsed")

# ─── Custom CSS Theme: Modern ───
st.markdown(
    """
    <style>
    /* ── CSS Custom Properties for theming ── */
    :root {
        --accent: #0e7490;
        --accent-hover: #0d5d77;
        --text-primary: #1e293b;
        --text-secondary: #64748b;
        --text-muted: #94a3b8;
        --bg-app: #f8fafc;
        --bg-card: #ffffff;
        --bg-input: #ffffff;
        --border: #e2e8f0;
        --border-focus: var(--accent);
        --shadow-sm: 0 1px 2px rgba(15,23,42,0.04);
        --shadow-md: 0 4px 12px rgba(15,23,42,0.06);
        --radius-sm: 4px;
        --radius-md: 8px;
        --radius-lg: 12px;
        --space-xs: 4px;
        --space-sm: 8px;
        --space-md: 16px;
        --space-lg: 24px;
        --space-xl: 32px;
    }

    /* Dark mode support (manual toggle later) */
    [data-theme="dark"] {
        --text-primary: #f1f5f9;
        --text-secondary: #94a3b8;
        --text-muted: #64748b;
        --bg-app: #0f172a;
        --bg-card: #1e293b;
        --bg-input: #1e293b;
        --border: #334155;
    }

    /* ── Base ── */
    .stApp {
        background: var(--bg-app);
        color: var(--text-primary);
        font-family: 'Segoe UI', system-ui, -apple-system, sans-serif;
    }

    .block-container {
        padding-top: var(--space-xl);
        padding-bottom: var(--space-xl);
        max-width: 1100px;
    }

    /* ── Typography ── */
    h1, h2, h3, h4, h5, h6 {
        font-weight: 700;
        line-height: 1.25;
        color: var(--text-primary);
    }
    h1 { font-size: 2.25rem; letter-spacing: -0.02em; }
    h2 { font-size: 1.75rem; letter-spacing: -0.01em; }
    h3 { font-size: 1.25rem; }

    p, li, .stMarkdown {
        color: var(--text-secondary);
        line-height: 1.6;
    }

    /* ── Buttons ── */
    .stButton > button,
    .stFormSubmitButton > button {
        background: var(--accent);
        color: #ffffff;
        border: none;
        border-radius: var(--radius-md);
        font-weight: 600;
        font-size: 0.9rem;
        padding: 0.6rem 1.25rem;
        transition: background-color 0.15s ease, box-shadow 0.15s ease;
        box-shadow: var(--shadow-sm);
    }
    .stButton > button:hover,
    .stFormSubmitButton > button:hover {
        background: var(--accent-hover);
        box-shadow: var(--shadow-md);
        color: #ffffff;
        border: none;
    }
    .stButton > button:focus,
    .stFormSubmitButton > button:focus {
        outline: none;
        box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 30%, transparent);
    }

    /* Secondary / ghost button style */
    .stButton > button[kind="secondary"],
    .skip-button > button {
        background: transparent !important;
        color: var(--accent) !important;
        border: 1px solid var(--border) !important;
    }
    .stButton > button[kind="secondary"]:hover,
    .skip-button > button:hover {
        background: color-mix(in srgb, var(--accent) 8%, transparent) !important;
        border-color: var(--accent) !important;
        color: var(--accent) !important;
    }

    /* ── Inputs ── */
    .stTextInput > div > div > input,
    .stNumberInput > div > div > input,
    .stSelectbox > div > div > div,
    .stTextArea > div > div > textarea {
        background: var(--bg-input);
        border: 1px solid var(--border);
        border-radius: var(--radius-md);
        color: var(--text-primary);
        font-size: 0.95rem;
        padding: 0.5rem 0.75rem;
        transition: border-color 0.15s ease, box-shadow 0.15s ease;
    }
    .stTextInput > div > div > input:focus,
    .stNumberInput > div > div > input:focus,
    .stSelectbox > div > div > div:focus-within,
    .stTextArea > div > div > textarea:focus {
        border-color: var(--border-focus);
        box-shadow: 0 0 0 3px color-mix(in srgb, var(--accent) 20%, transparent);
        outline: none;
    }

    /* ── Tabs ── */
    .stTabs [data-baseweb="tab-list"] {
        gap: var(--space-xs);
        background: transparent;
        border-bottom: 1px solid var(--border);
        padding-bottom: 0;
    }
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        border: none;
        border-bottom: 2px solid transparent;
        border-radius: 0;
        padding: var(--space-sm) var(--space-md);
        font-weight: 600;
        font-size: 0.9rem;
        color: var(--text-muted);
        transition: color 0.15s ease, border-color 0.15s ease;
    }
    .stTabs [data-baseweb="tab"]:hover {
        color: var(--text-secondary);
    }
    .stTabs [aria-selected="true"] {
        color: var(--accent) !important;
        border-bottom-color: var(--accent) !important;
        background: transparent !important;
    }

    /* ── Chat messages ── */
    .stChatMessage {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius-lg);
        padding: var(--space-md);
        margin-bottom: var(--space-md);
    }
    .stChatMessage[data-testid="stChatMessageUser"] {
        border-color: color-mix(in srgb, var(--accent) 30%, var(--border));
    }
    .stChatMessage[data-testid="stChatMessageAssistant"] {
        border-color: var(--border);
    }

    /* ── Form elements ── */
    .stForm {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius-lg);
        padding: var(--space-lg);
    }

    /* ── Data frames ── */
    .stDataFrame {
        border: 1px solid var(--border);
        border-radius: var(--radius-lg);
        overflow: hidden;
    }

    /* ── Expander ── */
    .stExpander {
        border: 1px solid var(--border);
        border-radius: var(--radius-lg);
    }
    .stExpander > summary {
        font-weight: 600;
        color: var(--text-primary);
    }

    /* ── Metrics ── */
    [data-testid="stMetric"] {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius-lg);
        padding: var(--space-md);
    }

    /* ── Dividers ── */
    hr, .stDivider {
        border: none;
        border-top: 1px solid var(--border);
        margin: var(--space-lg) 0;
    }

    /* ── Hide sidebar ── */
    [data-testid="stSidebar"] { display: none; }
    header[data-testid="stHeader"] { background: transparent; }

    /* ── Login / Landing page ── */
    .hero-header {
        background: var(--accent);
        color: #ffffff;
        padding: var(--space-xl);
        border-radius: var(--radius-lg);
        margin-bottom: var(--space-xl);
        text-align: center;
    }
    .hero-title {
        font-size: 3rem;
        font-weight: 900;
        margin: 0;
        letter-spacing: -0.03em;
    }
    .hero-subtitle {
        font-size: 1.125rem;
        opacity: 0.9;
        margin-top: var(--space-sm);
    }
    .auth-form {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius-lg);
        padding: var(--space-xl);
        max-width: 420px;
        margin: 0 auto var(--space-xl);
    }
    .auth-title {
        font-size: 1.5rem;
        font-weight: 700;
        color: var(--text-primary);
        margin: 0 0 var(--space-xs);
    }
    .auth-subtitle {
        color: var(--text-secondary);
        margin: 0 0 var(--space-lg);
    }

    /* ── KPI / Metric cards ── */
    .kpi-card {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius-lg);
        padding: var(--space-md) var(--space-lg);
        text-align: center;
        margin-bottom: var(--space-md);
    }
    .kpi-value {
        font-size: 2rem;
        font-weight: 800;
        color: var(--accent);
        line-height: 1.2;
    }
    .kpi-label {
        font-size: 0.75rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        color: var(--text-muted);
        margin-top: var(--space-xs);
    }

    /* ── Expense rows ── */
    .expense-row {
        background: var(--bg-card);
        border: 1px solid var(--border);
        border-radius: var(--radius-md);
        padding: var(--space-md);
        margin-bottom: var(--space-sm);
        transition: box-shadow 0.15s ease, border-color 0.15s ease;
    }
    .expense-row:hover {
        box-shadow: var(--shadow-md);
        border-color: var(--accent);
    }

    /* ── Status badges ── */
    .badge {
        display: inline-block;
        padding: var(--space-xs) var(--space-sm);
        border-radius: var(--radius-sm);
        font-size: 0.7rem;
        font-weight: 600;
        text-transform: uppercase;
        letter-spacing: 0.03em;
    }
    .badge-fixed { background: #fee2e2; color: #991b1b; }
    .badge-crucial { background: #fef3c7; color: #92400e; }
    .badge-discretionary { background: #dcfce7; color: #166534; }
    .badge-success { background: #dcfce7; color: #166534; }
    .badge-warning { background: #fef3c7; color: #92400e; }
    .badge-error { background: #fee2e2; color: #991b1b; }

    /* ── Scrollbar ── */
    ::-webkit-scrollbar { width: 8px; height: 8px; }
    ::-webkit-scrollbar-track { background: transparent; }
    ::-webkit-scrollbar-thumb { background: var(--border); border-radius: 4px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--text-muted); }
    </style>
    """,
    unsafe_allow_html=True,
)

# Apply font preference from session state
if "user_prefs" in st.session_state and st.session_state.user_prefs.get("font_family"):
    st.markdown(
        f"""
        <style>
        .stApp {{
            font-family: '{st.session_state.user_prefs['font_family']}', sans-serif;
        }}
        </style>
        """,
        unsafe_allow_html=True,
    )

# ─── DB init: users table + preferences ───
def _ensure_users_table(conn):
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            created_at TEXT
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS user_preferences (
            user_id INTEGER PRIMARY KEY,
            monthly_income REAL DEFAULT 0,
            emergency_fund_target REAL DEFAULT 0,
            preferred_lang TEXT DEFAULT 'en',
            currency TEXT DEFAULT 'GEL',
            theme TEXT DEFAULT 'light',
            font_family TEXT DEFAULT 'Segoe UI',
            notifications_enabled INTEGER DEFAULT 1,
            auto_categorize INTEGER DEFAULT 1,
            show_charts INTEGER DEFAULT 1,
            default_expense_type TEXT DEFAULT 'fixed',
            budget_alert_threshold REAL DEFAULT 0.8,
            bill_processing_method TEXT DEFAULT 'openrouter',
            created_at TEXT,
            updated_at TEXT
        )
        """
    )
    conn.commit()


def _hash_password(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def _register_user(conn, username: str, password: str):
    c = conn.cursor()
    c.execute("SELECT id FROM users WHERE username=?", (username,))
    if c.fetchone():
        return False, "Username already taken."
    pw_hash = _hash_password(password)
    c.execute(
        "INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)",
        (username, pw_hash, datetime.now().isoformat()),
    )
    conn.commit()
    return True, "Account created successfully."


def _verify_user(conn, username: str, password: str):
    c = conn.cursor()
    c.execute("SELECT id, password_hash FROM users WHERE username=?", (username,))
    row = c.fetchone()
    if not row:
        return False, None
    if _hash_password(password) == row[1]:
        return True, row[0]
    return False, None


# ─── Preference helpers ───
def _ensure_preference_row(conn, user_id: int):
    c = conn.cursor()
    c.execute("SELECT user_id FROM user_preferences WHERE user_id=?", (user_id,))
    if not c.fetchone():
        now = datetime.now().isoformat()
        c.execute(
            """INSERT INTO user_preferences
               (user_id, monthly_income, emergency_fund_target, preferred_lang,
                currency, theme, font_family, notifications_enabled, auto_categorize,
                show_charts, default_expense_type, budget_alert_threshold,
                bill_processing_method, created_at, updated_at)
               VALUES (?, 0, 0, 'en', 'GEL', 'light', 'Segoe UI', 1, 1, 1, 'fixed', 0.8, 'openrouter', ?, ?)""",
            (user_id, now, now),
        )
        conn.commit()
    # Migration: add missing columns if they don't exist
    c.execute("PRAGMA table_info(user_preferences)")
    columns = [row[1] for row in c.fetchall()]
    if "bill_processing_method" not in columns:
        c.execute("ALTER TABLE user_preferences ADD COLUMN bill_processing_method TEXT DEFAULT 'openrouter'")
        conn.commit()
    if "currency" not in columns:
        c.execute("ALTER TABLE user_preferences ADD COLUMN currency TEXT DEFAULT 'GEL'")
        conn.commit()
    if "openrouter_key" not in columns:
        c.execute("ALTER TABLE user_preferences ADD COLUMN openrouter_key TEXT DEFAULT ''")
        conn.commit()
    if "font_family" not in columns:
        c.execute("ALTER TABLE user_preferences ADD COLUMN font_family TEXT DEFAULT 'Segoe UI'")
        conn.commit()


def load_preferences(conn, user_id: int) -> dict:
    _ensure_preference_row(conn, user_id)
    c = conn.cursor()
    c.execute("SELECT * FROM user_preferences WHERE user_id=?", (user_id,))
    row = c.fetchone()
    cols = [d[0] for d in c.description]
    return dict(zip(cols, row)) if row else {}


def save_preferences(conn, user_id: int, **kwargs):
    _ensure_preference_row(conn, user_id)
    allowed = [
        "monthly_income", "emergency_fund_target", "preferred_lang", "currency",
        "theme", "font_family", "notifications_enabled", "auto_categorize", "show_charts",
        "default_expense_type", "budget_alert_threshold", "bill_processing_method",
        "openrouter_key",
    ]
    sets = []
    values = []
    for k, v in kwargs.items():
        if k in allowed:
            sets.append(f"{k}=?")
            values.append(v)
    if not sets:
        return
    sets.append("updated_at=?")
    values.append(datetime.now().isoformat())
    values.append(user_id)
    c = conn.cursor()
    c.execute(f"UPDATE user_preferences SET {', '.join(sets)} WHERE user_id=?", values)
    conn.commit()


# ─── Geolocation helper ───
def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle distance between two points in km."""
    R = 6371.0  # Earth radius in km
    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = math.sin(dlat / 2) ** 2 + math.cos(math.radians(lat1)) * math.cos(math.radians(lat2)) * math.sin(dlon / 2) ** 2
    return R * 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))


# ─── OCR Helper ───
def extract_text_from_image(uploaded_file):
    try:
        import pytesseract
        from PIL import Image
        if uploaded_file.type == "application/pdf":
            try:
                from pdf2image import convert_from_bytes
                images = convert_from_bytes(uploaded_file.read())
                text = ""
                for img in images:
                    text += pytesseract.image_to_string(img) + "\n"
                return text
            except ImportError:
                st.error("❌ PDF support requires pdf2image: pip install pdf2image")
                return None
        else:
            image = Image.open(uploaded_file)
            return pytesseract.image_to_string(image)
    except ImportError:
        st.error("❌ OCR requires tesseract: pip install pytesseract && apt-get install tesseract-ocr")
        return None
    except Exception as e:
        st.error(f"❌ OCR error: {str(e)}")
        return None


def extract_expense_from_text(text: str, openrouter_key: str):
    try:
        extract_prompt = f"""You are an expense extraction agent for Georgia households.
Extract ONLY a JSON object from this OCR text:
{{
  "amount": number (in GEL),
  "category": string (e.g., "Food", "Transport", "Utilities", "Rent"),
  "type": string ("fixed", "crucial", "discretionary"),
  "description": string (brief description),
  "date": string (YYYY-MM-DD format, use today if unclear)
}}

Return ONLY the JSON object, nothing else.

OCR Text:
{text}"""
        headers = {"Authorization": f"Bearer {openrouter_key}", "Content-Type": "application/json"}
        payload = {"model": "openrouter/free",
                   "messages": [{"role": "user", "content": extract_prompt}],
                   "temperature": 0.0}
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
                             headers=headers, json=payload, timeout=20)
        if resp.status_code == 200:
            content = resp.json()["choices"][0]["message"]["content"].strip()
            json_match = _re.search(r'\{[^}]+\}', content)
            if json_match:
                data = _json.loads(json_match.group())
                if "error" not in data and data.get("amount", 0) > 0:
                    return data
        return None
    except Exception:
        return None


def process_bill_image(uploaded_file, openrouter_key, method):
    try:
        if method == "ocr":
            text = extract_text_from_image(uploaded_file)
            if text:
                return extract_expense_from_text(text, openrouter_key)
            return None
        else:
            b64_image = base64.b64encode(uploaded_file.read()).decode()
            extract_prompt = """You are an expense extraction agent for Georgia households.
Extract ONLY a JSON object from this bill/receipt image:
{
  "amount": number (in GEL),
  "category": string (e.g., "Food", "Transport", "Utilities", "Rent"),
  "type": string ("fixed", "crucial", "discretionary"),
  "description": string (brief description),
  "date": string (YYYY-MM-DD format, use today if unclear)
}

Return ONLY the JSON object, nothing else."""
            messages = [
                {"role": "user", "content": [
                    {"type": "text", "text": extract_prompt},
                    {"type": "image_url", "image_url": {"url": f"data:{uploaded_file.type};base64,{b64_image}"}}
                ]}
            ]
            headers = {"Authorization": f"Bearer {openrouter_key}", "Content-Type": "application/json"}
            payload = {"model": "openrouter/free", "messages": messages, "temperature": 0.0}
            try:
                resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
                                 headers=headers, json=payload, timeout=20)
                if resp.status_code == 200:
                    content = resp.json()["choices"][0]["message"]["content"].strip()
                    json_match = _re.search(r'\{[^}]+\}', content)
                    if json_match:
                        return _json.loads(json_match.group())
                return None
            except Exception:
                return None
        return None
    except Exception:
        return None


# ─── Session state ───
if "budget_setup_done" not in st.session_state:
    st.session_state.budget_setup_done = False
    st.session_state.monthly_income = 0.0
    st.session_state.emergency_fund_target = 0.0
    st.session_state.expenses = []

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

if "openrouter_key" not in st.session_state:
    st.session_state.openrouter_key = ""

if "user_lang" not in st.session_state:
    st.session_state.user_lang = "en"

if "editing_expense_id" not in st.session_state:
    st.session_state.editing_expense_id = None

if "is_logged_in" not in st.session_state:
    st.session_state.is_logged_in = False
    st.session_state.username = ""
    st.session_state.user_id = None

if "editing_expense_id" not in st.session_state:
    st.session_state.editing_expense_id = None

if "is_logged_in" not in st.session_state:
    st.session_state.is_logged_in = False
    st.session_state.username = ""
    st.session_state.user_id = None

if "flow_step" not in st.session_state:
    st.session_state.flow_step = "landing"

if "user_prefs" not in st.session_state:
    st.session_state.user_prefs = {}

if "generating" not in st.session_state:
    st.session_state.generating = False

if "cancel_generation" not in st.session_state:
    st.session_state.cancel_generation = False

# ─── Sync expenses from DB to session state ───
def sync_expenses_from_db(conn, user_id: int):
    """Sync expenses from SQLite into session state. Call this whenever user changes."""
    st.session_state.expenses = get_all_expenses(conn, user_id)


def refresh_expenses(conn, user_id: int):
    """Refresh expenses from DB. Call after any add/edit/delete operation."""
    st.session_state.expenses = get_all_expenses(conn, user_id)


# ─── AI helpers ───


# ─── AI helpers ───
def detect_lang(text: str) -> str:
    """Simple heuristic: if Georgian chars present, respond in Georgian."""
    if _re.search(r"[Ⴀ-ჿ]", text):
        return "ka"
    return "en"


def get_llm_response(
    system_prompt: str,
    user_prompt: str,
    openrouter_key: str,
    temperature: float = 0.3,
) -> str:
    """Call OpenRouter LLM."""
    try:
        headers = {"Authorization": f"Bearer {openrouter_key}", "Content-Type": "application/json"}
        payload = {
            "model": "openrouter/free",
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": temperature,
        }
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
                             headers=headers, json=payload, timeout=20)
        if resp.status_code == 200:
            data = resp.json()
            return data["choices"][0]["message"]["content"]
        return f"⚠️ LLM error: {resp.status_code}"
    except Exception as e:
        return f"⚠️ Could not reach LLM: {str(e)[:100]}"


# ─── Language Agent ───
class LanguageAgent:
    """Handles language detection, translation, and localization for Georgian/English."""

    def __init__(self, openrouter_key: str):
        self.key = openrouter_key

    def detect_language(self, text: str) -> str:
        """Detect if text is Georgian or English."""
        if _re.search(r"[Ⴀ-ჿ]", text):
            return "ka"
        return "en"

    def translate(self, text: str, target_lang: str, openrouter_key: str) -> str:
        """Translate text to target language using OpenRouter."""
        try:
            prompt = f"Translate to {'Georgian' if target_lang == 'ka' else 'English'}: {text}"
            headers = {"Authorization": f"Bearer {openrouter_key}", "Content-Type": "application/json"}
            payload = {"model": "openrouter/free",
                       "messages": [{"role": "user", "content": prompt}],
                       "temperature": 0.0}
            resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
                                 headers=headers, json=payload, timeout=20)
            if resp.status_code == 200:
                return resp.json()["choices"][0]["message"]["content"].strip()
        except Exception:
            pass
        return text

    def format_currency(self, amount: float, lang: str) -> str:
        """Format currency based on locale."""
        if lang == "ka":
            return f"{amount:,.2f} ₾"  # Georgian Lari
        return f"{amount:,.2f} GEL"

    def format_date(self, date_str: str, lang: str) -> str:
        """Format date for locale."""
        return date_str

    def localize_response(self, text: str, lang: str, openrouter_key: str) -> str:
        """Ensure response is in correct language."""
        if lang == "ka" and not self._is_georgian(text):
            return self.translate(text, "ka", openrouter_key)
        return text

    def _is_georgian(self, text: str) -> bool:
        return bool(_re.search(r"[Ⴀ-ჿ]", text))


# ─── Math Agent ───
class MathAgent:
    """Handles financial calculations: interest, loans, savings goals, analysis."""

    def __init__(self):
        pass

    def compound_interest(self, principal: float, rate: float,
                          time_years: float, compounds_per_year: int = 12) -> dict:
        """Calculate compound interest."""
        amount = principal * (1 + rate / compounds_per_year) ** (compounds_per_year * time_years)
        interest = amount - principal
        return {
            "final_amount": round(amount, 2),
            "total_interest": round(interest, 2),
            "monthly_interest": round(interest / (time_years * 12), 2)
        }

    def savings_goal(self, target_amount: float, monthly_saving: float,
                     annual_rate: float = 0.05) -> dict:
        """Calculate time to reach savings goal."""
        if monthly_saving <= 0:
            return {"error": "Monthly saving must be positive"}

        rate_monthly = annual_rate / 12
        if rate_monthly == 0:
            months = target_amount / monthly_saving
        else:
            months = math.log(1 + target_amount * rate_monthly / monthly_saving) / math.log(1 + rate_monthly)

        return {
            "months_needed": math.ceil(months),
            "years": round(months / 12, 1),
            "total_contributed": round(monthly_saving * months, 2)
        }

    def loan_payment(self, principal: float, annual_rate: float, years: int) -> dict:
        """Calculate monthly loan payment."""
        rate_monthly = annual_rate / 12
        months = years * 12
        if rate_monthly == 0:
            payment = principal / months
        else:
            payment = principal * (rate_monthly * (1 + rate_monthly)**months) / \
                      ((1 + rate_monthly)**months - 1)
        return {
            "monthly_payment": round(payment, 2),
            "total_paid": round(payment * months, 2),
            "total_interest": round(payment * months - principal, 2)
        }

    def budget_projection(self, income: float, expenses: dict, months: int = 12) -> dict:
        """Project budget over time."""
        monthly_expenses = sum(expenses.values())
        monthly_surplus = income - monthly_expenses

        return {
            "monthly_surplus": round(income - monthly_expenses, 2),
            "projected_savings": round((income - monthly_expenses) * months, 2),
            "emergency_fund_months": round((income * 3) / max(monthly_expenses, 1), 1) if monthly_expenses > 0 else 0,
            "savings_rate": round((income - monthly_expenses) / income * 100, 1) if income > 0 else 0
        }

    def expense_analysis(self, expenses: list) -> dict:
        """Analyze expense patterns."""
        if not expenses:
            return {}

        df = pd.DataFrame(expenses)
        df["date"] = pd.to_datetime(df["date"])
        df["month"] = df["date"].dt.to_period("M")

        monthly = df.groupby("month")["amount"].sum()

        return {
            "avg_monthly": round(monthly.mean(), 2),
            "max_month": round(monthly.max(), 2),
            "min_month": round(monthly.min(), 2),
            "trend": "increasing" if len(monthly) > 1 and monthly.iloc[-1] > monthly.iloc[0] else "stable",
            "by_category": df.groupby("category")["amount"].sum().to_dict(),
            "by_type": df.groupby("type")["amount"].sum().to_dict()
        }

    def budget_analysis(self, budget: dict) -> dict:
        """Analyze budget health."""
        income = budget.get("income", 0)
        remaining = budget.get("remaining", 0)
        spent = budget.get("total_spent", 0)

        if income == 0:
            return {"status": "no_income"}

        spent_pct = (spent / income) * 100 if income > 0 else 0
        remaining_pct = (remaining / income) * 100 if income > 0 else 0

        return {
            "spent_percentage": round(spent_pct, 1),
            "remaining_percentage": round(remaining_pct, 1),
            "health": "excellent" if remaining_pct > 0.3 else "good" if remaining_pct > 0.2 else "warning" if remaining_pct > 0.1 else "critical",
        }


# ─── Agent decision helpers ───
def agent_decide_price_search(user_prompt: str, openrouter_key: str) -> str:
    """
    Step 1 of agentic loop: ask LLM if this question needs a price search.
    Returns "YES" or "NO".
    """
    prompt = f"""
You are a routing agent for Homelander, a household finance assistant for Georgia.

User said: "{user_prompt}"

Decide if this question REQUIRES searching for current product prices on gamige.com
(e.g., "how much do eggs cost", "cheapest store for milk", "ფასი", "სად რომ ყიდი beat").
Reply with exactly one word: YES or NO.
"""
    try:
        headers = {
            "Authorization": f"Bearer {openrouter_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "openrouter/free",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
        }
        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=20,
        )
        if resp.status_code == 200:
            data = resp.json()
            answer = data["choices"][0]["message"]["content"].strip().upper()
            if "YES" in answer:
                return "YES"
            return "NO"
        return "NO"
    except Exception:
        return "NO"


def agent_decide_add_expense(user_prompt: str, openrouter_key: str) -> str:
    """
    Step 1 of agentic loop: ask LLM if this question requires adding an expense.
    Returns "YES" or "NO".
    """
    prompt = f"""
You are an expense routing agent for Homelander.
User said: "{user_prompt}"

Decide if this REQUIRES adding a new expense to the budget tracker.
Examples of YES:
- "I spent 25 GEL on bus today"
- "Added 50 GEL for groceries yesterday"
- "Record 100 GEL rent payment"
Examples of NO:
- "How much did I spend?"
- "Cheapest store for milk?"
- "Give me savings advice"
Reply YES or NO only.
"""
    try:
        headers = {
            "Authorization": f"Bearer {openrouter_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": "openrouter/free",
            "messages": [{"role": "user", "content": prompt}],
            "temperature": 0.0,
        }
        resp = requests.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers=headers,
            json=payload,
            timeout=20,
        )
        if resp.status_code == 200:
            ans = resp.json()["choices"][0]["message"]["content"].strip().upper()
            if "YES" in ans:
                return "YES"
            return "NO"
        return "NO"
    except Exception:
        return "NO"


def run_price_search_tool(user_prompt: str) -> str:
    try:
        scraper = GamigeScraper(delay=0.5)
        products = scraper.search(user_prompt)
        if products:
            p = products[0]
            return (
                f"\n\n[TOOL RESULT: gamige.com price search]\nProduct: {user_prompt}\n"
                f"Best match: {p.name}\nCheapest: {p.cheapest_store} at {p.lowest_price} GEL\n"
                f"Most expensive: {p.most_expensive_store} at {p.highest_price} GEL\n"
                f"Savings: {p.savings_vs_most_expensive()} GEL\n"
                f"Stores: " + ", ".join(f"{s.store}={s.current_price} GEL" for s in p.stores[:5]) + "."
            )
        return "\n\n[TOOL RESULT: gamige.com price search - no products found]\n"
    except Exception as e:
        return f"\n\n[TOOL RESULT: error - {str(e)[:80]}]\n"


def run_web_search_fallback(user_prompt: str) -> str:
    """
    Fallback when gamige price search returns nothing:
    search the web via local SearXNG.
    If SearXNG is down/unconfigured, returns a neutral message
    (no infrastructure details leak to the user).
    """
    result = run_searxng_search_tool(user_prompt)
    # If the SearXNG tool itself couldn't be reached, result says "no results found"
    # but the server logged the real reason. We return a graceful note.
    if "no results found" in result:
        return (
            "\n\n[TOOL RESULT: web search unavailable — SearXNG not running.\n"
            "The price search found no products in local price sources.\n"
            "Try: (1) a more specific product name, (2) checking in-store prices directly.\n"
        )
    return result


def run_add_expense_tool(user_prompt: str, conn, user_id) -> str:
    """Step 2 of agentic loop: extract expense entities from user message
    and insert into SQLite database."""
    try:
        extract_prompt = f"""
You are an expense extraction agent. Parse the user's message and extract expense details.

User said: "{user_prompt}"

Extract and return ONLY a JSON object with these fields:
- amount: number (the expense amount)
- category: string (e.g., "Food", "Transport", "Utilities", "Rent")
- type: string ("fixed", "crucial", or "discretionary")
- description: string (brief description)
- date: string in YYYY-MM-DD format (use today if not specified)

Today is {datetime.now().strftime("%Y-%m-%d")}.

If you cannot extract a clear amount, return {{"error": "no amount found"}}.
"""
        headers = {"Authorization": f"Bearer {st.session_state.openrouter_key}", "Content-Type": "application/json"}
        payload = {"model": "openrouter/free",
                   "messages": [{"role": "user", "content": extract_prompt}],
                   "temperature": 0.0}
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
                             headers={"Authorization": f"Bearer {st.session_state.openrouter_key}", "Content-Type": "application/json"},
                             json={"model": "openrouter/free", "messages": [{"role": "user", "content": extract_prompt}], "temperature": 0.0}, timeout=20)
        if resp.status_code != 200:
            return None
        content = resp.json()["choices"][0]["message"]["content"].strip()
        json_match = _re.search(r'\{[^}]+\}', content)
        if not json_match:
            return None
        data = _json.loads(json_match.group())
        if "error" in data:
            return None
        amount = float(data.get("amount", 0))
        category = data.get("category", "Other")
        exp_type = data.get("type", "crucial")
        description = data.get("description", "")
        exp_date = data.get("date", datetime.now().strftime("%Y-%m-%d"))
        if amount <= 0:
            return None
        add_expense(conn, user_id, exp_date, category, amount, description, exp_type.lower())
        return (
            f"\n\n[EXPENSE ADDED]\n"
            f"Amount: {amount:.2f} GEL\n"
            f"Category: {category}\n"
            f"Type: {exp_type}\n"
            f"Description: {description}\n"
            f"Date: {exp_date}\n"
        )
    except Exception:
        return None


def agent_decide_cashback_search(user_prompt: str, openrouter_key: str) -> str:
    """
    Ask LLM if this question requires checking cashback offers.
    Returns "YES" or "NO".
    """
    prompt = f"""
You are a cashback routing agent for Homelander.
User said: "{user_prompt}"

Decide if this REQUIRES checking current cashback offers at Georgian banks.
Examples of YES:
- "Where can I get cashback for groceries?"
- "Which bank has cashback at supermarkets?"
- "How can I save with bank cashback?"
- "ბანკის კეშბექი სუპერმარკეტზე?"

Examples of NO:
- "How much did I spend?"
- "Cheapest store for milk?"
- "How much should I save?"

Reply YES or NO only.
"""
    try:
        headers = {"Authorization": f"Bearer {openrouter_key}", "Content-Type": "application/json"}
        payload = {"model": "openrouter/free",
                   "messages": [{"role": "user", "content": prompt}],
                   "temperature": 0.0}
        resp = requests.post("https://openrouter.ai/api/v1/chat/completions",
                             headers=headers, json=payload, timeout=20)
        if resp.status_code == 200:
            ans = resp.json()["choices"][0]["message"]["content"].strip().upper()
            return "YES" if "YES" in ans else "NO"
        return "NO"
    except Exception:
        return "NO"


def should_cashback_search(user_prompt: str, openrouter_key: str) -> str:
    """Wrapper for cashback search decision."""
    return agent_decide_cashback_search(user_prompt, openrouter_key)


def run_cashback_search(user_prompt: str) -> str:
    """Run cashback search and return formatted results."""
    try:
        rag = CashbackRAG("cashback.db")
        context = rag.get_context(user_prompt, max_offers=5)
        if context.strip():
            return context
        return "\n\n[CASHBACK SOURCE]\nNo active cashback offers found. Try checking back later or try a different store.\n"
    except Exception as e:
        return f"\n\n[CASHBACK SOURCE]\nError loading cashback data: {str(e)[:80]}\n"


# ─── run_agent_turn: Main agentic loop with language + math agents ───
def run_agent_turn(user_prompt: str, lang: str, budget: dict, openrouter_key: str, conn, user_id) -> str:
    """Step 3 of agentic loop: decide which tool(s) to call, then answer."""
    # Initialize specialized agents
    lang_agent = LanguageAgent(openrouter_key)
    math_agent = MathAgent()

    # Step 1: Language agent - detect language
    detected_lang = lang_agent.detect_language(user_prompt)
    if detected_lang != lang:
        lang = detected_lang
        st.session_state.user_lang = lang

    # Step 2: Price search tool
    should_search = agent_decide_price_search(user_prompt, openrouter_key)
    price_info = ""
    if should_search == "YES":
        price_info = run_price_search_tool(user_prompt)
        # Fallback to web search when local price sources have no results
        if "no products found" in price_info:
            price_info = run_web_search_fallback(user_prompt)

    # Step 3: Expense add tool
    should_add = agent_decide_add_expense(user_prompt, openrouter_key)
    add_result = ""
    expense_added = False

    if should_add == "YES":
        add_result = run_add_expense_tool(user_prompt, conn, user_id)
        if add_result:
            expense_added = True

    # Step 4: Cashback search tool
    cashback_info = ""
    if should_cashback_search(user_prompt, openrouter_key):
        cashback_info = run_cashback_search(user_prompt)

    # Step 5: RAG tool
    rag_info = ""
    rag = WebRAG(max_chunks=3)
    for chunk in rag.search_topics(user_prompt):
        rag_info += f"\n\n[RAG SOURCE: {chunk.source}]\n{chunk.text}"
    if rag_info and should_search == "NO" and not expense_added and not should_cashback_search(user_prompt, openrouter_key):
        rag_info = f"\n\n[RAG CONTEXT]\n{rag_info}"

    # Step 6: Math agent analysis - check if user asks math-related questions
    math_info = ""
    math_keywords = ["interest", "loan", "savings", "budget", "percent", "%", "rate", "compound",
                     "invest", "credit", "loan", "mortgage", "analysis", "savings", "deposit", "loan", "mortgage"]
    user_prompt_lower = user_prompt.lower()
    needs_math = any(kw in user_prompt_lower for kw in math_keywords)

    math_info = ""
    if needs_math:
        math_info = f"\n\n[MATH ANALYSIS]\n"
        if any(kw in user_prompt_lower for kw in ["interest", "compound"]):
            math_info += "I can calculate compound interest. Tell me: principal amount, annual interest rate (%), and years.\n"
        elif any(kw in user_prompt_lower for kw in ["loan", "mortgage", "credit"]):
            math_info += "I can calculate loan payments. Tell me: principal amount, annual interest rate (%), and loan term in years.\n"
        elif any(kw in user_prompt_lower for kw in ["savings", "save", "goal", "emergency"]):
            math_info += "I can help calculate savings goals. Tell me: target amount, monthly amount you can save, and current annual interest rate (%):\n"
        else:
            math_info += "I can help with financial calculations: compound interest, loan payments, savings goals, budget analysis. What would you like to calculate?\n"
    else:
        math_info = ""

    # Step 6: RAG (Wikipedia)
    rag_info = ""
    rag_keywords = ["interest rate", "inflation", "savings", "inflation rate", "bank", "currency", "money", "budget", "deposit", "loan"]
    needs_rag = any(kw in user_prompt.lower() for kw in math_keywords + ["inflation", "interest", "savings", "budget", "bank", "currency", "money", "deposit", "loan"])

    rag = WebRAG(max_chunks=3)
    for chunk in rag.search_topics(user_prompt):
        rag_info += f"\n\n[RAG SOURCE: {chunk.source}]\n{chunk.text}"
    if rag_info and should_search == "NO" and not expense_added and not should_cashback_search(user_prompt, openrouter_key):
        rag_info = f"\n\n[RAG CONTEXT]\n{rag_info}"

    # Build system prompt with all agent outputs
    if expense_added:
        system_prompt = f"""You are a helpful financial assistant for Georgia households.
You just successfully added an expense to the user's budget tracker.

Current user budget context:
- Monthly income: {budget['income']}₾
- Emergency fund target: {budget['emergency_target']}₾
- Budget remaining: {budget['remaining']}₾
- Expenses tracked: {budget['expense_count']} items

{add_result}

{price_info}

{cashback_info}

{math_info}

{rag_info}

Answer in {"Georgian" if lang == "ka" else "English"}. Be practical and concise.
Confirm the expense was added and give a brief tip if relevant."""
    elif lang == "ka":
        system_prompt = f"""You are a helpful financial assistant for Georgia households. Speak ONLY Georgian.
Budget: income {budget['income']}₾, emergency target {budget['emergency_target']}₾,
remaining {budget['remaining']}₾, expenses {budget['expense_count']}.
Help with budget, expenses, prices, savings.
{price_info}
{cashback_info}
{math_info}
{rag_info}"""
    else:
        system_prompt = f"""You are a helpful financial assistant for Georgia households.
Budget: income {budget['income']}₾, emergency target {budget['emergency_target']}₾,
remaining {budget['remaining']}₾, expenses {budget['expense_count']} items.
Help with budget, expenses, prices, savings.
{price_info}
{cashback_info}
{math_info}
{rag_info}

HUMAN-IN-THE-LOOP RULE (MANDATORY):
NEVER add an expense without explicit user confirmation.
When you want to add an expense, reply ONLY with a confirmation question in this format:
⚠️ Proposed expense: {{amount}}₾ {{category}} ({{type}}) for "{{description}}" on {{date}}.
Reply YES to confirm, NO to cancel, or provide corrections.
DO NOT call any tool to add the expense until the user explicitly confirms."""

    return get_llm_response(system_prompt, user_prompt, openrouter_key)


# ─── DB helpers ───
def load_sqlite(path="finance.db"):
    conn = sqlite3.connect(path)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS expenses (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER,
            date TEXT, category TEXT, amount REAL,
            description TEXT, type TEXT
        )
        """
    )
    c.execute("PRAGMA table_info(expenses)")
    columns = [row[1] for row in c.fetchall()]
    if "user_id" not in columns:
        c.execute("ALTER TABLE expenses ADD COLUMN user_id INTEGER")
    _ensure_users_table(conn)
    conn.commit()
    return conn


def add_expense(conn, user_id, date, category, amount, description="", exp_type="fixed"):
    c = conn.cursor()
    c.execute(
        "INSERT INTO expenses (user_id, date, category, amount, description, type) VALUES (?, ?, ?, ?, ?)",
        (user_id, date, category, amount, description, exp_type),
    )
    conn.commit()


def update_expense(conn, exp_id, date, category, amount, description, exp_type):
    c = conn.cursor()
    c.execute(
        "UPDATE expenses SET date=?, category=?, amount=?, description=?, type=? WHERE id=?",
        (date, category, amount, description, exp_type, exp_id),
    )
    conn.commit()


def delete_expense(conn, exp_id):
    c = conn.cursor()
    c.execute("DELETE FROM expenses WHERE id=?", (exp_id,))
    conn.commit()


def get_all_expenses(conn, user_id):
    c = conn.cursor()
    c.execute("SELECT id, date, category, amount, description, type FROM expenses WHERE user_id=? ORDER BY date DESC", (user_id,))
    return [{"id": r[0], "date": r[1], "category": r[2], "amount": r[3], "description": r[4], "type": r[5]} for r in c.fetchall()]


def compute_budget(expenses, income, emergency_target):
    total_spent = sum(e["amount"] for e in expenses)
    fixed = [e for e in expenses if e["type"] == "fixed"]
    crucial = [e for e in expenses if e["type"] == "crucial"]
    discretionary = [e for e in expenses if e["type"] == "discretionary"]
    return {
        "income": income, "emergency_target": emergency_target,
        "budget": income - emergency_target, "total_spent": total_spent,
        "remaining": income - emergency_target - total_spent,
        "fixed_total": sum(e["amount"] for e in fixed),
        "crucial_total": sum(e["amount"] for e in crucial),
        "discretionary_total": sum(e["amount"] for e in discretionary),
        "expense_count": len(expenses), "fixed_count": len(fixed),
        "crucial_count": len(crucial), "discretionary_count": len(discretionary),
    }


def get_expenses_for_month(conn, user_id, year, month):
    all_e = get_all_expenses(conn, user_id)
    prefix = f"{year}-{month:02d}-"
    return [e for e in all_e if e["date"].startswith(prefix)]


# ─── Charts ───
def type_pie_chart(expenses):
    fixed_t = sum(e["amount"] for e in expenses if e["type"] == "fixed")
    crucial_t = sum(e["amount"] for e in expenses if e["type"] == "crucial")
    disc_t = sum(e["amount"] for e in expenses if e["type"] == "discretionary")
    if not any([fixed_t, crucial_t, disc_t]):
        return None
    fig = go.Figure(data=[go.Pie(labels=["🔴 Fixed", "🟡 Crucial", "🟢 Discretionary"],
                                 values=[fixed_t, crucial_t, disc_t], hole=0.4,
                                 marker_colors=["#e74c3c", "#f39c12", "#27ae60"])])
    fig.update_layout(title="Expenses by Type", height=300,
                      margin=dict(t=40, b=20, l=20, r=20))
    return fig


def monthly_trend_chart(expenses, months_back=6):
    if not expenses:
        return None
    df = pd.DataFrame(expenses)
    df["date"] = pd.to_datetime(df["date"])
    df["month"] = df["date"].dt.to_period("M").astype(str)
    monthly = df.groupby("month")["amount"].sum().reset_index().sort_values("month").tail(months_back)
    fig = px.line(monthly, x="month", y="amount", markers=True,
                  title="Monthly Spending Trend", labels={"month": "Month", "amount": "Amount (₾)"})
    fig.update_traces(line_color="#0e7490", line_width=3)
    fig.update_layout(height=300, margin=dict(t=40, b=20, l=20, r=20))
    fig.update_yaxes(tickformat=".0f")
    return fig


# ─── About content ───
ABOUT_TOP = """
Homelander helps non-experienced households track income & expenses,
find the cheapest products in Georgia stores, and get practical savings advice.
Built for an AI agent builder program — Georgian context, local-first data.
"""

ABOUT_BOTTOM = """
---
"""


# ─── FLOW: Landing → OpenRouter → App → Settings → About ───
if st.session_state.flow_step == "landing":
    # ── PAGE 1: Landing (About + Sign in / Sign up) ──
    _greeting = f"Welcome back, {st.session_state.username}! 👋" if st.session_state.username else "AI Financial Assistant for Georgia Households"
    st.markdown(
        f"""
        <div style="font-size: 3rem; font-weight: 900; color: #0e7490; letter-spacing: -2px;">HL</div>
        <p class="hero-subtitle">{_greeting}</p>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(ABOUT_TOP)
    st.markdown(ABOUT_BOTTOM)

    auth_tab1, auth_tab2 = st.tabs(["🔑 Sign In", "✨ Create Account"])
    conn = load_sqlite()

    with auth_tab1:
        with st.form("signin_form"):
            si_user = st.text_input("Username", placeholder="Enter your username")
            si_pass = st.text_input("Password", type="password", placeholder="Enter your password")
            si_sub = st.form_submit_button("Sign In", use_container_width=True)
            if si_sub:
                ok, uid = _verify_user(conn, si_user, si_pass)
                if ok:
                    st.session_state.is_logged_in = True
                    st.session_state.username = si_user
                    st.session_state.user_id = uid
                    st.session_state.user_prefs = load_preferences(conn, uid)
                    st.session_state.budget_setup_done = True
                    st.session_state.openrouter_key = st.session_state.user_prefs.get("openrouter_key", "")
                    st.session_state.flow_step = "app"
                    st.success("✅ Signed in successfully")
                    st.rerun()
                else:
                    st.error("❌ Invalid username or password")

    with auth_tab2:
        with st.form("signup_form"):
            su_user = st.text_input("Username", placeholder="Choose a username")
            su_pass = st.text_input("Password", type="password", placeholder="Create a password")
            su_pass2 = st.text_input("Confirm Password", type="password", placeholder="Confirm your password")
            su_sub = st.form_submit_button("Create Account", use_container_width=True)
            if su_sub:
                if not su_user or not su_pass:
                    st.error("⚠️ Fill in all fields")
                elif su_pass != su_pass2:
                    st.error("⚠️ Passwords do not match")
                else:
                    ok, msg = _register_user(conn, su_user, su_pass)
                    if ok:
                        st.success("✅ Account created — now sign in")
                    else:
                        st.error(f"❌ {msg}")

    st.markdown(ABOUT_BOTTOM)

elif st.session_state.flow_step == "openrouter":
    st.markdown(
        """
        <div class="or-page">
            <div class="or-card">
                <div class="or-icon">🔑</div>
                <h2 class="or-title">OpenRouter API Key</h2>
                <p class="or-subtitle">Connect your OpenRouter account to enable AI features</p>
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    c1, c2 = st.columns([3, 1])
    with c1:
        or_key = st.text_input("OpenRouter API Key", type="password",
                               value=st.session_state.openrouter_key, key="or_key_input",
                               placeholder="sk-or-v1-...")
    with c2:
        st.markdown("<br>", unsafe_allow_html=True)
        skip = st.button("Skip", use_container_width=True, key="skip_or")

    if skip or or_key:
        st.session_state.openrouter_key = or_key or ""
        st.session_state.flow_step = "app"
        st.rerun()

    st.info("💡 You can skip this — budget tracking works without it.")

    st.markdown('<div class="about-card">', unsafe_allow_html=True)
    st.markdown(ABOUT_BOTTOM)
    st.markdown('</div>', unsafe_allow_html=True)

elif st.session_state.flow_step == "settings":
    st.title("⚙️ Settings")
    conn = load_sqlite()
    user_prefs = load_preferences(conn, st.session_state.user_id)

    with st.form("settings_form"):
        st.subheader("📊 Budget Settings")
        c1, c2 = st.columns(2)
        with c1:
            monthly_income = st.number_input("Monthly Income (GEL)", min_value=0.0, value=float(user_prefs.get("monthly_income", 0)), step=10.0)
            currency = st.selectbox("Currency", ["GEL", "USD", "EUR"], index=["GEL", "USD", "EUR"].index(user_prefs.get("currency", "GEL")))
        with c2:
            emergency_target = st.number_input("Emergency Fund Target (GEL)", min_value=0.0, value=float(user_prefs.get("emergency_fund_target", 0)), step=10.0)
            preferred_lang = st.selectbox("Language", ["en", "ka"], index=["en", "ka"].index(user_prefs.get("preferred_lang", "en")))

        st.subheader("🧾 Bill Processing Method")
        st.caption("Choose how to process uploaded bill images:")
        bill_method = st.selectbox(
            "Bill Processing",
            ["OpenRouter (AI Vision)", "OCR (Local Tesseract)"],
            index=0 if user_prefs.get("bill_processing_method", "openrouter") == "openrouter" else 1
        )

        st.subheader("🔤 Font Preference")
        font_options = ["Segoe UI", "Arial", "Roboto", "Georgia", "Courier New"]
        selected_font = st.selectbox("Font", font_options,
                                     index=font_options.index(user_prefs.get("font_family", "Segoe UI")))

        st.subheader("🔔 Notifications & Behavior")
        c1, c2 = st.columns(2)
        with c1:
            notifications = st.checkbox("Enable Notifications", value=bool(user_prefs.get("notifications_enabled", 1)))
            auto_categorize = st.checkbox("Auto-categorize Expenses", value=bool(user_prefs.get("auto_categorize", 1)))
        with c2:
            show_charts = st.checkbox("Show Charts", value=bool(user_prefs.get("show_charts", 1)))
            budget_alert = st.slider("Budget Alert Threshold (%)", min_value=0.0, max_value=1.0, value=float(user_prefs.get("budget_alert_threshold", 0.8)), step=0.1)

        st.subheader("🔑 OpenRouter API Key")
        or_key = st.text_input("OpenRouter API Key", type="password",
                               value=st.session_state.openrouter_key, key="or_key_settings_input",
                               placeholder="sk-or-v1-...")
        st.caption("Optional - only needed for AI chat features")

        save_settings = st.form_submit_button("💾 Save Settings")
        if save_settings:
            save_preferences(conn, st.session_state.user_id,
                monthly_income=monthly_income,
                emergency_fund_target=emergency_target,
                preferred_lang=preferred_lang,
                currency=currency,
                notifications_enabled=1 if notifications else 0,
                auto_categorize=1 if auto_categorize else 0,
                show_charts=1 if show_charts else 0,
                default_expense_type=user_prefs.get("default_expense_type", "fixed"),
                budget_alert_threshold=budget_alert,
                bill_processing_method="openrouter" if bill_method.startswith("OpenRouter") else "ocr",
                openrouter_key=or_key,
                font_family=selected_font
            )
            st.session_state.monthly_income = monthly_income
            st.session_state.emergency_fund_target = emergency_target
            st.session_state.openrouter_key = or_key
            st.session_state.user_prefs = load_preferences(conn, st.session_state.user_id)
            st.success("✅ Settings saved successfully!")
            st.rerun()

    st.divider()

    # Admin panel access (only visible to admin user)
    if st.session_state.username == "admin":
        if st.button("🔧 Admin Panel", key="go_admin"):
            st.session_state.flow_step = "admin"
            st.rerun()

    col1, col2 = st.columns(2)
    with col1:
        if st.button("← Back to App", key="settings_back"):
            st.session_state.flow_step = "app"
            st.rerun()

elif st.session_state.flow_step == "admin":
    from finance_agent.admin import admin_page
    admin_page()

elif st.session_state.flow_step == "about":
    st.title("ℹ️ About Homelander")
    st.markdown('<div class="about-card">', unsafe_allow_html=True)
    st.markdown(ABOUT_TOP)
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('<div class="about-card">', unsafe_allow_html=True)
    st.markdown(ABOUT_BOTTOM)
    st.markdown('</div>', unsafe_allow_html=True)
    if st.button("← Back to app", key="back_to_app"):
        st.session_state.flow_step = "app"
        st.rerun()

elif st.session_state.flow_step == "app":
    _greeting = f"Welcome back, {st.session_state.username}!" if st.session_state.username else ""
    c1, c2 = st.columns([4, 1])
    with c1:
        st.title(f"Homelander {f'— {_greeting}' if _greeting else ''}")
    with c2:
        if st.button("⚙️ Settings", key="go_settings_from_app", use_container_width=True):
            st.session_state.flow_step = "settings"
            st.rerun()

    tab1, tab2, tab3 = st.tabs(["📅 Calendar", "💡 Financial Advice Agent", "📊 Analytics & Goals"])

    conn = load_sqlite()
    uid = st.session_state.user_id

    if not st.session_state.budget_setup_done:
        st.header("📋 Budget Setup Wizard")
        c1, c2 = st.columns(2)
        with c1:
            income = st.number_input("Monthly income (₾)", min_value=0, value=int(st.session_state.monthly_income))
        with c2:
            emergency = st.number_input("Emergency fund target (₾)", min_value=0, value=int(st.session_state.emergency_fund_target))
        if st.button("🚀 Initialize Budget", type="primary", key="init_budget"):
            if income > 0:
                st.session_state.monthly_income = income
                st.session_state.emergency_fund_target = emergency
                st.session_state.budget_setup_done = True
                save_preferences(conn, uid,
                    monthly_income=income,
                    emergency_fund_target=emergency,
                    default_expense_type="fixed"
                )
                st.rerun()
            else:
                st.error("Monthly income must be > 0")

    if st.session_state.budget_setup_done:
        with tab1:
            st.header("📅 Monthly Calendar — Daily Expenditure Tracking")
            month_date = st.date_input("📅 Select month",
                                       value=date(datetime.today().year, datetime.today().month, 1))
            year, month = month_date.year, month_date.month
            month_expenses = get_expenses_for_month(conn, uid, year, month)
            by_day = {}
            for e in month_expenses:
                d = e["date"][8:10]
                by_day[d] = by_day.get(d, 0.0) + e["amount"]

            num_days = cal.monthrange(year, month)[1]
            first_weekday = cal.monthrange(year, month)[0]
            weeks, week = [], [None] * first_weekday
            for d in range(1, num_days + 1):
                week.append(d)
                if len(week) == 7:
                    weeks.append(week); week = []
            if week:
                weeks.append(week)

            for week in weeks:
                cols = st.columns(7)
                for i, d in enumerate(week):
                    with cols[i]:
                        if d is None:
                            st.markdown("****"); st.caption("")
                        else:
                            total = by_day.get(f"{d:02d}", 0.0)
                            st.markdown(f"**{d:02d}**"); st.caption(f"💸 {total:.2f} ₾")

            st.divider()
            st.subheader("➕ Add New Expense")
            with st.form("expense_form", clear_on_submit=True):
                c1, c2, c3 = st.columns(3)
                with c1:
                    exp_date = st.date_input("Date", value=month_date)
                with c2:
                    exp_amount = st.number_input("Amount (₾)", min_value=0.0, step=1.0)
                with c3:
                    exp_category = st.text_input("Category (e.g., Food, Transport, Utilities)")
                c1, c2 = st.columns(2)
                with c1:
                    exp_type = st.radio("Type", ["Fixed", "Crucial", "Discretionary"], horizontal=True)
                with c2:
                    exp_description = st.text_input("Description (optional)")
                if st.form_submit_button("Add Expense", key="add_expense") and exp_amount > 0 and exp_category:
                    add_expense(conn, uid, exp_date.isoformat(), exp_category,
                                exp_amount, exp_description or "", exp_type.lower())
                    refresh_expenses(conn, uid)
                    st.success("✅ Expense added"); st.rerun()

            st.subheader(f"📊 {year}-{month:02d} Summary")
            c1, c2 = st.columns(2)
            with c1:
                st.markdown(f'<div class="kpi-card"><div class="kpi-value">{sum(by_day.values()):,.2f} ₾</div><div class="kpi-label">Month total</div></div>', unsafe_allow_html=True)
            with c2:
                st.markdown(f'<div class="kpi-card"><div class="kpi-value">{len(by_day)}</div><div class="kpi-label">Days with spending</div></div>', unsafe_allow_html=True)

            st.subheader("📈 Visual Analytics")
            t_fig = type_pie_chart(month_expenses)
            if t_fig: st.plotly_chart(t_fig, use_container_width=True)
            all_expenses = get_all_expenses(conn, uid)
            trend_fig = monthly_trend_chart(all_expenses, 6)
            if trend_fig: st.plotly_chart(trend_fig, use_container_width=True)

            st.subheader("✏️ Manage Expenses")
            if month_expenses:
                for e in month_expenses:
                    tc = {"fixed": "type-fixed", "crucial": "type-crucial", "discretionary": "type-discretionary"}.get(e["type"], "")
                    c1, c2, c3 = st.columns([4, 1, 1])
                    with c1:
                        st.markdown(f"<span class='{tc}'>{e['type']}</span> **{e['category']}** — {e['amount']:.2f} ₾ <span style='color:#888'>({e['date']})</span>",
                                    unsafe_allow_html=True)
                        if e.get("description"): st.caption(e["description"][:50])
                    with c2:
                        if st.button("✏️", key=f"edit_{e['id']}"):
                            st.session_state.editing_expense_id = e["id"]; st.rerun()
                    with c3:
                        if st.button("🗑️", key=f"del_{e['id']}"):
                            delete_expense(conn, e["id"])
                            refresh_expenses(conn, uid)
                            st.success("✅ Deleted"); st.rerun()
                    if st.session_state.editing_expense_id == e["id"]:
                        with st.form(f"edit_form_{e['id']}"):
                            e1, e2, e3, e4 = st.columns(4)
                            with e1: new_date = st.date_input("Date", value=datetime.fromisoformat(e["date"]).date())
                            with e2: new_amount = st.number_input("Amount", min_value=0.0, value=float(e["amount"]), step=1.0)
                            with e3: new_category = st.text_input("Category", value=e["category"])
                            with e4: new_type = st.selectbox("Type", ["Fixed", "Crucial", "Discretionary"], index=["fixed", "crucial", "discretionary"].index(e["type"]))
                            new_desc = st.text_input("Description", value=e.get("description", ""))
                            sc1, sc2 = st.columns(2)
                            with sc1: save_btn = st.form_submit_button("💾 Save")
                            with sc2: cancel_btn = st.form_submit_button("❌ Cancel")
                            if save_btn and new_category:
                                update_expense(conn, e["id"], new_date.isoformat(),
                                               new_category, new_amount, new_desc, new_type.lower())
                                refresh_expenses(conn, uid)
                                st.session_state.editing_expense_id = None; st.success("✅ Updated"); st.rerun()
                            if cancel_btn:
                                st.session_state.editing_expense_id = None; st.rerun()
            else:
                st.info("No expenses this month yet.")

        with tab2:
            st.header("💡 Financial Advice Agent")
            st.caption("Ask anything — budget, savings, overspending, cheapest Georgia prices.")

            c1, c2, c3 = st.columns(3)
            with c1:
                if st.button("🛡️ Emergency fund advice", key="quick_emergency"):
                    st.session_state.chat_history.append(
                        {"role": "user", "content": "How much should I save for an emergency fund based on my income?"}); st.rerun()
            with c2:
                if st.button("📉 Am I overspending?", key="quick_overspend"):
                    st.session_state.chat_history.append(
                        {"role": "user", "content": "Am I overspending this month? Analyze my tracked expenses."}); st.rerun()
            with c3:
                if st.button("💰 Savings advice", key="quick_savings"):
                    st.session_state.chat_history.append(
                        {"role": "user", "content": "Give me practical savings advice based on my current budget."}); st.rerun()

            for msg in st.session_state.chat_history:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])

            uploaded_file = st.file_uploader("Upload bill/receipt image", type=["png", "jpg", "jpeg", "pdf"])
            if uploaded_file is not None and st.session_state.openrouter_key:
                bill_method = st.session_state.user_prefs.get("bill_processing_method", "openrouter")
                result = process_bill_image(uploaded_file, st.session_state.openrouter_key, bill_method)
                if result:
                    add_expense(conn, uid, result.get("date", datetime.now().strftime("%Y-%m-%d")),
                                result.get("category", "Other"), result.get("amount", 0),
                                result.get("description", ""), result.get("type", "crucial"))
                    cat_type_map = {"fixed": "🔴", "crucial": "🟡", "discretionary": "🟢"}
                    st.success(f"✅ {cat_type_map.get(result.get('type', ''), '')} {result.get('category', 'Other')} added: {result.get('amount', 0)} GEL - {result.get('date', datetime.now().strftime('%Y-%m-%d'))}")
                else:
                    st.error("❌ Could not extract expense info from image.")
            elif uploaded_file is not None and not st.session_state.openrouter_key:
                st.warning("⚠️ OpenRouter key required for bill processing.")

            # ── Chat input with stop button ────────────────────────
            if st.session_state.generating:
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.info("🤖 Generating response...")
                with col2:
                    if st.button("⏹ Stop", key="stop_gen", use_container_width=True):
                        st.session_state.cancel_generation = True
                        st.session_state.generating = False
                        st.rerun()
            else:
                if prompt := st.chat_input("Ask your financial advisor..."):
                    st.session_state.generating = True
                    st.session_state.cancel_generation = False
                    st.session_state.chat_history.append({"role": "user", "content": prompt})
                    with st.chat_message("user"): st.markdown(prompt)

                    lang = detect_lang(prompt); st.session_state.user_lang = lang
                    if not st.session_state.openrouter_key:
                        response = "⚠️ OpenRouter key not set. Add it to use the AI agent."
                    else:
                        budget = compute_budget(st.session_state.expenses,
                                                st.session_state.monthly_income,
                                                st.session_state.emergency_fund_target)
                        response = run_agent_turn(prompt, lang, budget, st.session_state.openrouter_key, conn, uid)

                    st.session_state.chat_history.append({"role": "assistant", "content": response})
                    st.session_state.generating = False
                    st.rerun()

# ─── Footer ───
st.divider()
col1, col2, col3 = st.columns(3)
with col1:
    if st.button("ℹ️ About", key="about_footer"):
        st.session_state.flow_step = "about"
        st.rerun()
with col2:
    if st.session_state.is_logged_in:
        if st.button("🚪 Sign Out", key="signout_footer"):
            # Clear all user session state
            for key in ["is_logged_in", "username", "user_id", "budget_setup_done",
                        "monthly_income", "emergency_fund_target", "expenses",
                        "chat_history", "user_prefs", "openrouter_key"]:
                if key in st.session_state:
                    del st.session_state[key]
            st.session_state.is_logged_in = False
            st.session_state.username = ""
            st.session_state.user_id = None
            st.session_state.flow_step = "landing"
            st.rerun()
with col3:
    st.caption("⚠️ Data stored locally (SQLite). No cloud sync. OpenRouter key stays in session only.")
