"""Sentiment analysis microservice."""
import logging

import requests
from fastapi import FastAPI, HTTPException

from app.sentiment_analyzer import SentimentAnalyzer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_INGESTION_URL = "http://localhost:8010"

app = FastAPI(title="Sentinel Sentiment Agent")
analyzer = SentimentAnalyzer()


@app.get("/analyze/{ticker}")
def analyze(ticker: str, company_name: str) -> dict:
    """
    company_name is required as a query param since NewsAPI's free tier
    searches by name, not ticker symbol (same reasoning as data-ingestion's
    news_client.py) — e.g. /analyze/AAPL?company_name=Apple
    """
    response = requests.get(f"{DATA_INGESTION_URL}/news/{company_name}", params={"days_back": 3})
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail="Failed to fetch news")

    articles = response.json()["articles"]
    result = analyzer.analyze(ticker, articles)
    result["ticker"] = ticker.upper()
    result["articles_analyzed"] = len(articles)
    return result


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}