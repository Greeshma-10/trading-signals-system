"""Paper trading simulator microservice."""
import logging

import requests
from fastapi import FastAPI
from pydantic import BaseModel

from app.db import init_db
from app.trading_engine import execute_decision
from app.portfolio import get_portfolio_summary, get_current_holdings

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_INGESTION_URL = "http://localhost:8010"

app = FastAPI(title="Sentinel Paper Trading Simulator")
init_db()


class ExecuteRequest(BaseModel):
    ticker: str
    decision: str
    confidence: str
    reasoning: str


@app.post("/execute")
def execute(req: ExecuteRequest) -> dict:
    price_resp = requests.get(f"{DATA_INGESTION_URL}/latest-price/{req.ticker}")
    price_resp.raise_for_status()
    price = price_resp.json()["price"]

    result = execute_decision(req.ticker, req.decision, req.confidence, price, req.reasoning)
    return result


@app.get("/portfolio")
def portfolio() -> dict:
    holdings = get_current_holdings()
    current_prices = {}
    for ticker in holdings:
        try:
            resp = requests.get(f"{DATA_INGESTION_URL}/latest-price/{ticker}")
            current_prices[ticker] = resp.json()["price"]
        except Exception as e:
            logger.warning(f"Could not fetch current price for {ticker}: {e}")
            current_prices[ticker] = 0.0

    return get_portfolio_summary(current_prices)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}