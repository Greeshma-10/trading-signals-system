"""
Trains a REGRESSION model predicting expected volatility magnitude over
the next 5 days, using a strict chronological train/test split to avoid
lookahead bias.
"""
import logging

import pandas as pd
import requests
import xgboost as xgb
from sklearn.metrics import r2_score, mean_absolute_error
import joblib

from app.features import build_features, build_labels

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

DATA_INGESTION_URL = "http://localhost:8010"

TRAINING_TICKERS = ["AAPL", "MSFT", "GOOGL", "AMZN", "NVDA", "JPM", "XOM", "JNJ", "WMT", "DIS", "V", "PG"]


def fetch_and_prepare(ticker: str) -> pd.DataFrame:
    response = requests.get(f"{DATA_INGESTION_URL}/price-history/{ticker}", params={"output_size": 500})
    response.raise_for_status()
    data = response.json()

    history = pd.DataFrame(data["history"])
    history["datetime"] = pd.to_datetime(history["datetime"])
    history = history.set_index("datetime").sort_index()
    history.columns = [c.capitalize() for c in history.columns]

    features = build_features(history)
    labels = build_labels(history)

    combined = features.copy()
    combined["label"] = labels
    combined["ticker"] = ticker
    combined = combined.dropna()
    return combined


def main() -> None:
    all_data = []
    for ticker in TRAINING_TICKERS:
        logger.info(f"Fetching and preparing data for {ticker}")
        try:
            df = fetch_and_prepare(ticker)
            all_data.append(df)
        except Exception as e:
            logger.warning(f"Skipping {ticker}: {e}")

    full_dataset = pd.concat(all_data).sort_index()
    logger.info(f"Total training rows: {len(full_dataset)}")
    logger.info(f"Label (future volatility) stats:\n{full_dataset['label'].describe()}")

    split_idx = int(len(full_dataset) * 0.8)
    split_date = full_dataset.index[split_idx]
    train = full_dataset.iloc[:split_idx]
    test = full_dataset.iloc[split_idx:]
    logger.info(f"Train: {len(train)} rows (up to {split_date}), Test: {len(test)} rows (after)")

    feature_cols = [c for c in full_dataset.columns if c not in ["label", "ticker"]]

    model = xgb.XGBRegressor(
        n_estimators=100,
        max_depth=4,
        learning_rate=0.05,
    )
    model.fit(train[feature_cols], train["label"])

    predictions = model.predict(test[feature_cols])

    print("\n--- Evaluation on held-out (future, unseen) test data ---")
    print(f"R²: {r2_score(test['label'], predictions):.3f}")
    print(f"MAE: {mean_absolute_error(test['label'], predictions):.4f}")
    print(f"Naive baseline MAE (always predict train mean): "
          f"{mean_absolute_error(test['label'], [train['label'].mean()] * len(test)):.4f}")

    print("\n--- Feature importance ---")
    importance = sorted(zip(feature_cols, model.feature_importances_), key=lambda x: -x[1])
    for feat, imp in importance:
        print(f"  {feat}: {imp:.3f}")

    joblib.dump(model, "movement_model.joblib")
    print("\nModel saved to movement_model.joblib")


if __name__ == "__main__":
    main()
