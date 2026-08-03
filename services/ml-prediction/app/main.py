"""ML prediction microservice — serves live volatility predictions using the trained model."""
import logging

import pandas as pd
import requests
import joblib
from fastapi import FastAPI, HTTPException

from app.features import build_features

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_INGESTION_URL = "http://localhost:8010"
MODEL_PATH = "movement_model.joblib"

app = FastAPI(title="Sentinel ML Prediction Service")

try:
    model = joblib.load(MODEL_PATH)
    logger.info("Loaded trained model successfully")
except FileNotFoundError:
    model = None
    logger.warning(f"No trained model found at {MODEL_PATH} — run app/train.py first")


@app.get("/predict/{ticker}")
def predict(ticker: str) -> dict:
    if model is None:
        raise HTTPException(status_code=503, detail="Model not trained yet — run training first")

    response = requests.get(f"{DATA_INGESTION_URL}/price-history/{ticker}", params={"output_size": 250})
    if response.status_code != 200:
        raise HTTPException(status_code=response.status_code, detail="Failed to fetch price history")

    data = response.json()
    history = pd.DataFrame(data["history"])
    history["datetime"] = pd.to_datetime(history["datetime"])
    history = history.set_index("datetime").sort_index()
    history.columns = [c.capitalize() for c in history.columns]

    features = build_features(history).dropna()
    if features.empty:
        raise HTTPException(status_code=422, detail="Insufficient history to compute features")

    latest_features = features.iloc[[-1]]  # most recent row only — this is the live prediction point
    predicted_volatility = float(model.predict(latest_features)[0])

    return {
        "ticker": ticker.upper(),
        "predicted_5d_volatility": round(predicted_volatility, 4),
        # Being honest in the API response itself about the model's real,
        # measured performance — not hiding the R²: 0.017 finding from
        # anything that consumes this output downstream
        "model_note": "Near-baseline predictive power (R² ~0.02 on holdout) — treat as low-confidence secondary signal",
    }


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "model_loaded": model is not None}