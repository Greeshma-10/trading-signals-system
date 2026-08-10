"""Decision synthesizer microservice — orchestrates all three analysts and produces a final call."""
import logging

import requests
from fastapi import FastAPI, HTTPException

from app.synthesizer import DecisionSynthesizer

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

TECHNICAL_URL = "http://localhost:8013"
ML_URL = "http://localhost:8011"
SENTIMENT_URL = "http://localhost:8012"

app = FastAPI(title="Sentinel Decision Synthesizer")
synthesizer = DecisionSynthesizer()


@app.get("/decide/{ticker}")
def decide(ticker: str, company_name: str) -> dict:
    ticker = ticker.upper()

    technical_resp = requests.get(f"{TECHNICAL_URL}/analyze/{ticker}", timeout=90)
    ml_resp = requests.get(f"{ML_URL}/predict/{ticker}", timeout=90)
    sentiment_resp = requests.get(f"{SENTIMENT_URL}/analyze/{ticker}", params={"company_name": company_name}, timeout=90)

    for resp, name in [(technical_resp, "technical"), (ml_resp, "ml"), (sentiment_resp, "sentiment")]:
        if resp.status_code != 200:
            raise HTTPException(status_code=502, detail=f"{name} analyst service failed: {resp.text}")

    technical = technical_resp.json()["indicators"]
    ml_prediction = ml_resp.json()
    sentiment = sentiment_resp.json()

    decision = synthesizer.synthesize(ticker, technical, ml_prediction, sentiment)

    return {
        "ticker": ticker,
        "technical": technical,
        "ml_prediction": ml_prediction,
        "sentiment": sentiment,
        "decision": decision,
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}