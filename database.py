"""
database.py — SQLite Database Layer
====================================
This module handles everything related to the SQLite database.
We use the built-in `sqlite3` library (no extra install needed).

Key concepts demonstrated:
  • Context-manager pattern (with conn) for safe transactions
  • Parameterised queries (? placeholders) to prevent SQL injection
"""

import sqlite3
from datetime import datetime

# ── Name of the database file (created automatically if it doesn't exist) ──
DB_NAME = "negotiations.db"


def init_db() -> None:
    """
    Create the 'negotiations' table if it doesn't already exist.
    Called once when the app starts so the database is always ready.

    Columns
    -------
    id             : Auto-incrementing primary key
    timestamp      : When the negotiation happened
    item_name      : The product being negotiated (e.g. "Used Honda Civic")
    buyer_limit    : Maximum the buyer is willing to pay
    seller_minimum : Minimum the seller will accept
    final_status   : 'Agreed' or 'Failed'
    final_price    : Agreed price (NULL if failed)
    total_turns    : How many back-and-forth turns it took
    """
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS negotiations (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp       TEXT    NOT NULL,
                item_name       TEXT    NOT NULL,
                buyer_limit     REAL    NOT NULL,
                seller_minimum  REAL    NOT NULL,
                final_status    TEXT    NOT NULL,
                final_price     REAL,
                total_turns     INTEGER NOT NULL
            )
        """)
        conn.commit()


def save_result(
    item_name: str,
    buyer_limit: float,
    seller_minimum: float,
    final_status: str,
    final_price: float | None,
    total_turns: int,
) -> None:
    """
    Insert one negotiation result into the database.

    Parameters
    ----------
    item_name      : Product name
    buyer_limit    : Buyer's maximum budget
    seller_minimum : Seller's minimum acceptable price
    final_status   : 'Agreed' or 'Failed'
    final_price    : The price they agreed on (or None)
    total_turns    : Number of turns the negotiation took
    """
    with sqlite3.connect(DB_NAME) as conn:
        cursor = conn.cursor()
        # We use ? placeholders — NEVER f-strings — to prevent SQL injection.
        cursor.execute(
            """
            INSERT INTO negotiations
                (timestamp, item_name, buyer_limit, seller_minimum,
                 final_status, final_price, total_turns)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                item_name,
                buyer_limit,
                seller_minimum,
                final_status,
                final_price,
                total_turns,
            ),
        )
        conn.commit()


def fetch_all() -> list[dict]:
    """
    Return every row from the negotiations table as a list of dicts.
    Using sqlite3.Row lets us access columns by name (like a dict).
    """
    with sqlite3.connect(DB_NAME) as conn:
        conn.row_factory = sqlite3.Row          # rows behave like dicts
        cursor = conn.cursor()
        cursor.execute(
            "SELECT * FROM negotiations ORDER BY id DESC"
        )
        rows = cursor.fetchall()
        # Convert each sqlite3.Row to a plain dict for Streamlit display
        return [dict(row) for row in rows]
