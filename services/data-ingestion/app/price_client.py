"""
Fetches historical price/volume data via Twelve Data's REST API —
a stable, documented API rather than yfinance's fragile Yahoo Finance
scraping (which we moved away from after hitting Yahoo's consent-wall
SSL errors, a known, widespread issue with that approach).
"""
import json
import logging
import time
from datetime import date
from pathlib import Path

import pandas as pd
import requests

from app.config import settings

logger = logging.getLogger(__name__)

BASE_URL = "https://api.twelvedata.com"

CACHE_DIR = Path(__file__).parent.parent / "price_cache"
CACHE_DIR.mkdir(exist_ok=True)


class PriceClient:
    def __init__(self) -> None:
        self.api_key = settings.twelvedata_api_key

    def get_history(self, ticker: str, output_size: int = 250) -> pd.DataFrame:
        """
        Fetches daily OHLCV history, cached per (ticker, day) to avoid
        hitting Twelve Data's free-tier rate limit — multiple services
        request the same ticker within one run, and daily bars don't
        change intraday, so caching is safe and correct, not a hack.
        """
        cache_file = CACHE_DIR / f"{ticker}_{output_size}_{date.today().isoformat()}.json"
        if cache_file.exists():
            logger.info(f"Using cached price history for {ticker}")
            cached = json.loads(cache_file.read_text())
            df = pd.DataFrame(cached)
            df["datetime"] = pd.to_datetime(df["datetime"])
            return df.set_index("datetime")

        logger.info(f"Fetching {output_size} days of price history for {ticker} (not cached)")

        response = requests.get(
            f"{BASE_URL}/time_series",
            params={
                "symbol": ticker,
                "interval": "1day",
                "outputsize": output_size,
                "apikey": self.api_key,
            },
        )
        data = response.json()

        # Twelve Data's free tier is rate-limited (8 req/min). Rather than
        # crash, back off and retry once.
        if data.get("code") == 429 or "rate limit" in str(data.get("message", "")).lower():
            logger.warning(f"Rate limited fetching {ticker}, waiting 60s and retrying once")
            time.sleep(60)
            response = requests.get(
                f"{BASE_URL}/time_series",
                params={
                    "symbol": ticker,
                    "interval": "1day",
                    "outputsize": output_size,
                    "apikey": self.api_key,
                },
            )
            data = response.json()

        if data.get("status") == "error":
            logger.warning(f"Twelve Data error for {ticker}: {data.get('message')}")
            return pd.DataFrame()

        values = data.get("values", [])
        if not values:
            logger.warning(f"No price history returned for {ticker}")
            return pd.DataFrame()

        df = pd.DataFrame(values)
        df["datetime"] = pd.to_datetime(df["datetime"])
        df = df.set_index("datetime").sort_index()

        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col])

        df.columns = [c.capitalize() for c in df.columns]

        cache_records = df.reset_index().copy()
        cache_records["datetime"] = cache_records["datetime"].astype(str)
        cache_file.write_text(json.dumps(cache_records.to_dict(orient="records")))

        return df

    def get_latest_price(self, ticker: str) -> float | None:
        """Fetches the current/most recent price — used for paper-trading execution."""
        response = requests.get(
            f"{BASE_URL}/price",
            params={"symbol": ticker, "apikey": self.api_key},
        )
        response.raise_for_status()
        data = response.json()

        if "price" not in data:
            logger.warning(f"Could not fetch latest price for {ticker}: {data}")
            return None
        return float(data["price"])
