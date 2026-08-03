"""
Stores daily portfolio value snapshots — the actual equity curve.
Reads the trade ledger directly (same SQLite file as paper-trading-sim)
to compute trade-level win rate, rather than duplicating trade data.
"""
import sqlite3
from pathlib import Path

# Points at the SAME database file paper-trading-sim uses — we're reading
# its ledger, not maintaining a separate copy, to avoid data duplication
# and the sync bugs that come with it
TRADING_DB_PATH = Path(__file__).parent.parent.parent / "paper-trading-sim" / "sentinel_portfolio.db"
SNAPSHOT_DB_PATH = Path(__file__).parent.parent / "performance_snapshots.db"


def get_trading_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(TRADING_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def get_snapshot_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(SNAPSHOT_DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    conn = get_snapshot_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS daily_snapshots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            date TEXT NOT NULL UNIQUE,
            portfolio_total_value REAL NOT NULL,
            benchmark_total_value REAL NOT NULL
        )
    """)
    conn.commit()
    conn.close()