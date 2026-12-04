"""RAG tool for querying cashback offers."""

import requests
import json as _json
import re as _re
from typing import Optional
from finance_agent.cashback_db import get_active_offers, search_offers


def load_cashback_db(path="cashback.db"):
    """Load or create cashback database."""
    import sqlite3
    conn = sqlite3.connect(path)
    c = conn.cursor()
    c.execute("""
        CREATE TABLE IF NOT EXISTS cashback_offers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            bank TEXT NOT NULL,
            brand TEXT NOT NULL,
            cashback_pct REAL NOT NULL,
            max_cashback REAL,
            card_type TEXT DEFAULT 'WM SOLO',
            start_date TEXT,
            end_date TEXT,
            description TEXT,
            url TEXT,
            scraped_at TEXT,
            UNIQUE(bank, brand, start_date, end_date)
        )
    """
    )
    conn.commit()
    return conn


def get_active_offers(conn) -> list:
    """Get currently active offers."""
    c = conn.cursor()
    c.execute("""
        SELECT bank, brand, cashback_pct, max_cashback, card_type,
               start_date, end_date, description, url, scraped_at
        FROM cashback_offers
        WHERE end_date IS NULL OR end_date >= date('now')
        ORDER BY cashback_pct DESC
    """)
    rows = c.fetchall()
    return [{
        "bank": r[0], "brand": r[1], "cashback_pct": r[2], "max_cashback": r[3],
        "card_type": r[4], "start_date": r[5], "end_date": r[6],
        "description": r[7], "url": r[8], "scraped_at": r[9]
    } for r in c.fetchall()]


def search_offers(conn, brand_query: str = "", min_cashback: float = 0.0) -> list:
    """Search offers by brand or minimum cashback."""
    c = conn.cursor()
    query = "SELECT bank, brand, cashback_pct, max_cashback, card_type, start_date, end_date, description, url, scraped_at FROM cashback_offers WHERE cashback_pct >= ?"
    params = [min_cashback]
    if brand_query:
        query += " AND brand LIKE ?"
        params.append(f"%{brand_query}%")
    query += " ORDER BY cashback_pct DESC"
    c.execute(query, params)
    rows = c.fetchall()
    return [{
        "bank": r[0], "brand": r[1], "cashback_pct": r[2], "max_cashback": r[3],
        "card_type": r[4], "start_date": r[5], "end_date": r[6],
        "description": r[7], "url": r[8], "scraped_at": r[9]
    } for r in c.fetchall()]


class CashbackRAG:
    """RAG tool for querying cashback offers."""

    def __init__(self, db_path: str = "cashback.db"):
        self.db_path = db_path

    def search(self, query: str, min_cashback: float = 0.0) -> list:
        """Search cashback offers by query."""
        import re as _re
        conn = self._get_conn()
        try:
            # Try to extract brand name from query
            brand_terms = _re.findall(r'[ა-ჰa-zA-Z]+', query)
            brand_query = " ".join(brand_terms[:3]) if brand_terms else ""
            return search_offers(conn, brand_query, 0.0)
        except Exception:
            return []

    def get_context(self, query: str, max_offers: int = 5) -> str:
        """Get formatted context string for RAG."""
        conn = self._get_conn()
        try:
            # Try to extract what user is looking for
            offers = search_offers(conn, query, 0.0)
            if not offers:
                return ""

            offers = offers[:max_offers]
            context = f"\n\n[CASHBACK OFFERS - {len(offers)} active]\n"
            for o in offers:
                max_info = f" (max {o['max_cashback']}₾)" if o['max_cashback'] else ""
                context += (
                    f"- {o['bank']}: {o['brand']} — {o['cashback_pct']}%{max_info} "
                    f"({o['card_type']})"
                )
                if o.get('end_date'):
                    context += f" until {o['end_date']}"
                context += "\n"
            return context
        except Exception:
            return ""

    def _get_conn(self):
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS cashback_offers (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                bank TEXT NOT NULL,
                brand TEXT NOT NULL,
                cashback_pct REAL NOT NULL,
                max_cashback REAL,
                card_type TEXT DEFAULT 'WM SOLO',
                start_date TEXT,
                end_date TEXT,
                description TEXT,
                url TEXT,
                scraped_at TEXT,
                UNIQUE(bank, brand, start_date, end_date)
            )
        """)
        return conn


def demo():
    """Quick demo."""
    rag = CashbackRAG(":memory:")
    context = rag.get_context("Togas cashback")
    print(context)


if __name__ == "__main__":
    demo()