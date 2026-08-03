"""Performance tracker microservice."""
import logging
from datetime import date

import requests
from fastapi import FastAPI

from app.db import init_db, get_snapshot_connection, get_trading_connection
from app.benchmark import get_benchmark_value
from app.metrics import compute_win_rate, compute_equity_curve_metrics

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

PAPER_TRADING_URL = "http://localhost:8015"

app = FastAPI(title="Sentinel Performance Tracker")
init_db()


@app.post("/snapshot")
def take_snapshot() -> dict:
    """
    Records today's portfolio value alongside the benchmark's value.
    Meant to be called once per day (by the scheduler, in the next milestone) —
    calling it multiple times same day just overwrites that day's row.
    """
    portfolio_resp = requests.get(f"{PAPER_TRADING_URL}/portfolio")
    portfolio_resp.raise_for_status()
    portfolio_value = portfolio_resp.json()["total_value"]

    conn = get_trading_connection()
    first_trade = conn.execute("SELECT MIN(timestamp) as t FROM trades").fetchone()
    conn.close()
    inception_date = first_trade["t"][:10] if first_trade["t"] else date.today().isoformat()

    benchmark_value = get_benchmark_value(inception_date)
    today = date.today().isoformat()

    conn = get_snapshot_connection()
    conn.execute(
        """INSERT INTO daily_snapshots (date, portfolio_total_value, benchmark_total_value)
           VALUES (?, ?, ?)
           ON CONFLICT(date) DO UPDATE SET
             portfolio_total_value = excluded.portfolio_total_value,
             benchmark_total_value = excluded.benchmark_total_value""",
        (today, portfolio_value, benchmark_value),
    )
    conn.commit()
    conn.close()

    return {"date": today, "portfolio_total_value": portfolio_value, "benchmark_total_value": benchmark_value}


@app.get("/performance")
def performance() -> dict:
    return {
        "win_rate": compute_win_rate(),
        "equity_curve": compute_equity_curve_metrics(),
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}