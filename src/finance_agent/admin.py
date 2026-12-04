"""Minimal admin panel for Homelander multi-user hosting.

Provides a simple page with:
  - Admin password protection (via session, env var ADMIN_PASSWORD)
  - Global settings: SearXNG URL, feature toggles, default currency
  - Button to reset all user data (admin only)
  - Health check for dependent services

Assumes:
  - Users log in via the existing auth flow (sign up / sign in)
  - The "admin" user is a regular user with ADMIN_PASSWORD set
  - Global settings are stored in SQLite and read at app startup
"""

import os
import re
from datetime import datetime

import sqlite3
import streamlit as st

# ─── DB helpers ───────────────────────────────────────────────────────

DB_PATH = "finance.db"


def _get_conn():
    import sqlite3 as _sqlite3
    conn = _sqlite3.connect(DB_PATH)
    c = conn.cursor()
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS admin_settings (
            key TEXT PRIMARY KEY,
            value TEXT,
            updated_at TEXT
        )
        """
    )
    c.execute(
        """
        CREATE TABLE IF NOT EXISTS admin_users (
            username TEXT PRIMARY KEY,
            password_hash TEXT,
            created_at TEXT
        )
        """
    )
    conn.commit()
    return conn


def init_admin(conn=None):
    """Initialize admin tables if they don't exist."""
    if conn is None:
        conn = _get_conn()
    c = conn.cursor()
    c.execute(
        "SELECT count(*) FROM admin_users WHERE username='admin'"
    )
    if c.fetchone()[0] == 0:
        # Default admin: username='admin', password from env ADMIN_PASSWORD
        pw = os.getenv("ADMIN_PASSWORD", "")
        pw_hash = (
            __import__("hashlib").sha256(pw.encode("utf-8")).hexdigest()
            if pw
            else ""
        )
        c.execute(
            "INSERT INTO admin_users (username, password_hash, created_at) VALUES (?,?,?)",
            ("admin", pw_hash, datetime.now().isoformat()),
        )
    conn.commit()


def get_admin_password():
    """Return the expected admin password (from env, masked in logs)."""
    pw = os.getenv("ADMIN_PASSWORD", "")
    # For verification in session, we compare hash of what user types
    return pw


def is_admin_session():
    """Check if the current session has admin privileges."""
    return st.session_state.get("is_admin", False)


def require_admin():
    """Show login form if not admin; set session if correct."""
    if is_admin_session():
        return

    st.title("🔐 Admin Login")
    with st.form("admin_login_form"):
        username = st.text_input("Username", value="admin")
        password = st.text_input("Password", type="password")
        submitted = st.form_submit_button("Sign in")
        if submitted:
            conn = _get_conn()
            c = conn.cursor()
            c.execute(
                "SELECT password_hash FROM admin_users WHERE username=?",
                (username,),
            )
            row = c.fetchone()
            if row and __import__("hashlib").sha256(password.encode("utf-8")).hexdigest() == row[0]:
                st.session_state["is_admin"] = True
                st.success("✅ Logged in as admin")
                st.rerun()
            else:
                st.error("❌ Invalid credentials")
    st.stop()


def get_setting(conn, key, default=""):
    """Read a global setting from the DB."""
    c = conn.cursor()
    c.execute("SELECT value FROM admin_settings WHERE key=?", (key,))
    row = c.fetchone()
    return row[0] if row else default


def set_setting(conn, key, value):
    """Write or update a global setting."""
    now = datetime.now().isoformat()
    c = conn.cursor()
    c.execute(
        "INSERT OR REPLACE INTO admin_settings (key, value, updated_at) VALUES (?,?,?)",
        (key, value, now),
    )
    conn.commit()


# ─── Default global settings ─────────────────────────────────────────

def load_global_settings():
    """Load all global settings at startup; set sensible defaults."""
    conn = _get_conn()
    init_admin(conn)

    # SearXNG URL — where the app searches the web
    SEARXNG_URL = get_setting(conn, "SEARXNG_URL", "http://localhost:8080/search")

    # Feature toggles (as strings "1"/"0")
    ENABLE_PRICE_SEARCH = get_setting(conn, "ENABLE_PRICE_SEARCH", "1")
    ENABLE_CASHBACK = get_setting(conn, "ENABLE_CASHBACK", "1")
    ENABLE_RAG = get_setting(conn, "ENABLE_RAG", "1")

    # Default currency for new users (if they don't set their own)
    DEFAULT_CURRENCY = get_setting(conn, "DEFAULT_CURRENCY", "GEL")

    # Default budget alert threshold (percentage)
    DEFAULT_BUDGET_ALERT = get_setting(conn, "DEFAULT_BUDGET_ALERT", "0.8")

    conn.close()

    return {
        "SEARXNG_URL": SEARXNG_URL,
        "ENABLE_PRICE_SEARCH": ENABLE_PRICE_SEARCH,
        "ENABLE_CASHBACK": ENABLE_CASHBACK,
        "ENABLE_RAG": ENABLE_RAG,
        "DEFAULT_CURRENCY": DEFAULT_CURRENCY,
        "DEFAULT_BUDGET_ALERT": DEFAULT_BUDGET_ALERT,
    }


# ─── Admin page ───────────────────────────────────────────────────────

def admin_page():
    """Render the admin settings page. Call from app.py flow step."""
    require_admin()  # this st.stop()s if not logged in

    st.title("⚙️ Admin Settings")
    st.caption(f"Logged in as: **{st.session_state.get('username', 'admin')}**")

    conn = _get_conn()
    init_admin(conn)
    settings = load_global_settings(conn) if "load_global_settings" in dir(load_global_settings) else load_global_settings()

    # We'll just call load_global_settings directly below to avoid circular import confusion
    # Actually let's re-fetch more simply:
    init_admin(conn)
    searxng_url = get_setting(conn, "SEARXNG_URL", "http://localhost:8080/search")
    enable_price = get_setting(conn, "ENABLE_PRICE_SEARCH", "1")
    enable_cashback = get_setting(conn, "ENABLE_CASHBACK", "1")
    enable_rag = get_setting(conn, "ENABLE_RAG", "1")
    default_currency = get_setting(conn, "DEFAULT_CURRENCY", "GEL")
    default_alert = get_setting(conn, "DEFAULT_BUDGET_ALERT", "0.8")

    with st.form("admin_settings_form"):
        st.subheader("🌐 Web Search")
        searxng_url = st.text_input("SearXNG URL", value=searxng_url,
                                     help="Base URL for SearXNG search API, e.g. http://localhost:8080/search")
        st.caption("All users' web search queries go here. Run: docker run -d -p 8080:8080 searxng/searxng:latest")

        st.subheader("🔧 Feature Flags")
        enable_price = st.checkbox("Enable price search (gamige.com)", value=enable_price == "1")
        enable_cashback = st.checkbox("Enable cashback offers", value=enable_cashback == "1")
        enable_rag = st.checkbox("Enable RAG / Wikipedia financial info", value=enable_rag == "1")

        st.subheader("💰 Defaults for new users")
        default_currency = st.selectbox("Default currency", ["GEL", "USD", "EUR"],
                                       index=["GEL", "USD", "EUR"].index(default_currency))
        default_alert = st.slider("Default budget alert threshold (%)", 0.0, 1.0,
                                   float(default_alert), 0.1)

        submitted = st.form_submit_button("💾 Save Settings")
        if submitted:
            c = conn.cursor()
            set_setting(conn, "SEARXNG_URL", searxng_url)
            set_setting(conn, "ENABLE_PRICE_SEARCH", "1" if enable_price else "0")
            set_setting(conn, "ENABLE_CASHBACK", "1" if enable_cashback else "0")
            set_setting(conn, "ENABLE_RAG", "1" if enable_rag else "0")
            set_setting(conn, "DEFAULT_CURRENCY", default_currency)
            set_setting(conn, "DEFAULT_BUDGET_ALERT", str(default_alert))
            st.success("✅ Settings saved successfully!")
            st.rerun()

    st.divider()
    st.subheader("🛠  Maintenance")
    if st.button("🗑  Reset all user data (admin only)"):
        c = conn.cursor()
        # Delete all expenses, goals, preferences — reset to clean state
        c.execute("DELETE FROM expenses")
        c.execute("DELETE FROM savings_goals")
        c.execute("DELETE FROM user_preferences")
        # Reset admin settings to defaults
        for key in ["SEARXNG_URL", "ENABLE_PRICE_SEARCH", "ENABLE_CASHBACK", "ENABLE_RAG", "DEFAULT_CURRENCY", "DEFAULT_BUDGET_ALERT"]:
            if key == "SEARXNG_URL":
                set_setting(conn, key, "http://localhost:8080/search")
            else:
                if key == "ENABLE_PRICE_SEARCH":
                    set_setting(conn, key, "1")
                elif key == "ENABLE_CASHBACK":
                    set_setting(conn, key, "1")
                elif key == "ENABLE_RAG":
                    set_setting(conn, key, "1")
                elif key == "DEFAULT_CURRENCY":
                    set_setting(conn, key, "GEL")
                elif key == "DEFAULT_BUDGET_ALERT":
                    set_setting(conn, key, "0.8")
        conn.commit()
        st.success("✅ All user data reset. Settings restored to defaults.")
        st.rerun()

    conn.close()


# ─── App flow integration ─────────────────────────────────────────────

# These functions are meant to be called from app.py flow steps
# e.g.: from app import admin_page, load_global_settings