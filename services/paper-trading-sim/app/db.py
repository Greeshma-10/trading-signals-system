"""
Immutable trade ledger using SQLite. Current portfolio state (cash,
holdings) is always DERIVED by replaying this ledger, never stored as
separately-mutated state — this is an event-sourcing pattern: the trade
log is the single source of truth, and "current state" is just a
computed projection of it at any point in time.
"""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent.parent / "sentinel_portfolio.db"

STARTING_CASH = 100_000.00


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS trades (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            timestamp TEXT NOT NULL,
            ticker TEXT NOT NULL,
            action TEXT NOT NULL CHECK(action IN ('BUY', 'SELL')),
            shares REAL NOT NULL,
            price REAL NOT NULL,
            total_value REAL NOT NULL,
            decision_confidence TEXT,
            reasoning TEXT
        )
    """)
    conn.commit()
    conn.close()