"""
Tracks what $100,000 invested in SPY (S&P 500 ETF) on the system's
first trading day would be worth today — the honest comparison point
for evaluating whether Sentinel's strategy actually adds value over
simply buying and holding the market.
"""
import logging

import requests

logger = logging.getLogger(__name__)

DATA_INGESTION_URL = "http://localhost:8010"
BENCHMARK_TICKER = "SPY"
STARTING_CASH = 100_000.00


def get_benchmark_value(inception_date: str) -> float:
    """
    Computes what STARTING_CASH invested in SPY on inception_date would
    be worth today, using real historical price data.
    """
    response = requests.get(
        f"{DATA_INGESTION_URL}/price-history/{BENCHMARK_TICKER}",
        params={"output_size": 250},
    )
    response.raise_for_status()
    data = response.json()

    history = {row["datetime"]: row["Close"] for row in data["history"]}

    if inception_date not in history:
        # Fall back to the earliest available date on or after inception —
        # markets are closed weekends/holidays, so the exact date may not exist
        available_dates = sorted(d for d in history if d >= inception_date)
        if not available_dates:
            logger.warning(f"No SPY data available on or after {inception_date}")
            return STARTING_CASH
        inception_date = available_dates[0]

    inception_price = history[inception_date]
    latest_date = max(history.keys())
    latest_price = history[latest_date]

    shares_bought = STARTING_CASH / inception_price
    current_value = shares_bought * latest_price
    return round(current_value, 2)