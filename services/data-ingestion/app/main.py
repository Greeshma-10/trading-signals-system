"""Data ingestion microservice — exposes price history and news over HTTP."""
import logging

from fastapi import FastAPI, HTTPException

from app.price_client import PriceClient
from app.news_client import NewsClient

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="Sentinel Data Ingestion Service")
price_client = PriceClient()
news_client = NewsClient()


@app.get("/price-history/{ticker}")
def price_history(ticker: str, output_size: int = 250) -> dict:
    history = price_client.get_history(ticker.upper(), output_size=output_size)
    if history.empty:
        raise HTTPException(status_code=404, detail=f"No price history found for {ticker}")

    # Convert to a JSON-friendly shape: list of records with date as a string
    records = history.reset_index().to_dict(orient="records")
    for r in records:
        r["datetime"] = r["datetime"].strftime("%Y-%m-%d")

    return {"ticker": ticker.upper(), "history": records}


@app.get("/latest-price/{ticker}")
def latest_price(ticker: str) -> dict:
    price = price_client.get_latest_price(ticker.upper())
    if price is None:
        raise HTTPException(status_code=404, detail=f"Could not fetch latest price for {ticker}")
    return {"ticker": ticker.upper(), "price": price}


@app.get("/news/{company_name}")
def news(company_name: str, days_back: int = 3) -> dict:
    articles = news_client.get_recent_news(company_name, days_back=days_back)
    return {"company_name": company_name, "articles": articles}


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
