"""Cashback offer database module."""

import sqlite3
from datetime import datetime
from typing import Optional
from finance_agent.cashback_tracker import CashbackOffer


def load_cashback_db(path="cashback.db"):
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
    """)
    conn.commit()
    return conn


def save_offer(conn, offer):
    """Save or update a cashback offer."""
    c = conn.cursor()
    c.execute("""
        INSERT OR REPLACE INTO cashback_offers
        (bank, brand, cashback_pct, max_cashback, card_type, start_date, end_date, description, url, scraped_at)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        offer.bank, offer.brand, offer.cashback_pct, offer.max_cashback,
        offer.card_type, offer.start_date, offer.end_date,
        offer.description, offer.url, offer.scraped_at
    ))
    conn.commit()


def get_all_offers(conn) -> list:
    c = conn.cursor()
    c.execute("""
        SELECT bank, brand, cashback_pct, max_cashback, card_type,
               start_date, end_date, description, url, scraped_at
        FROM cashback_offers
        ORDER BY cashback_pct DESC
    """)
    rows = c.fetchall()
    return [{
        "bank": r[0], "brand": r[1], "cashback_pct": r[2], "max_cashback": r[3],
        "card_type": r[4], "start_date": r[5], "end_date": r[6],
        "description": r[7], "url": r[8], "scraped_at": r[9]
    } for r in rows]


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
    } for r in rows]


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


def demo():
    conn = sqlite3.connect(":memory:")
    c = conn.cursor()
    c.execute("""
        CREATE TABLE cashback_offers (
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
    conn.commit()
    print("Cashback DB ready")


if __name__ == "__main__":
    demo()