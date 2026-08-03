"""Technical analysis microservice — calls data-ingestion over HTTP."""
import logging

import pandas as pd
import requests
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from app.indicators import compute_indicators

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_INGESTION_URL = "http://localhost:8010"

app = FastAPI(title="Sentinel Technical Analysis Service")


class TechnicalAnalysisResponse(BaseModel):
    ticker: str
    indicators: dict


@app.get("/analyze/{ticker}", response_model=TechnicalAnalysisResponse)
def analyze(ticker: str) -> TechnicalAnalysisResponse:
    response = requests.get(f"{DATA_INGESTION_URL}/price-history/{ticker}", params={"output_size": 250})
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail=response.json().get("detail"))

    data = response.json()
    history = pd.DataFrame(data["history"])
    history["datetime"] = pd.to_datetime(history["datetime"])
    history = history.set_index("datetime")
    history.columns = [c.capitalize() for c in history.columns]

    indicators = compute_indicators(history)
    return TechnicalAnalysisResponse(ticker=ticker.upper(), indicators=indicators)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
