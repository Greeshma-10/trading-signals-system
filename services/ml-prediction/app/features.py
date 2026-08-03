"""
Builds features for the movement-prediction model from raw price history.

Design principle: every feature here uses ONLY information available up
to and including the current day — no lookahead. This is what makes the
resulting model honest rather than an artifact of accidental cheating.
"""
import pandas as pd
import numpy as np


def build_features(price_history: pd.DataFrame) -> pd.DataFrame:
    """
    Given a DataFrame with Open/High/Low/Close/Volume (indexed by date),
    returns a DataFrame of engineered features, one row per day.
    """
    df = price_history.copy()

    # Recent returns — how much did price move over various windows?
    df["return_1d"] = df["Close"].pct_change(1)
    df["return_5d"] = df["Close"].pct_change(5)
    df["return_10d"] = df["Close"].pct_change(10)

    # Realized volatility — how much has the price been bouncing around?
    df["volatility_10d"] = df["return_1d"].rolling(10).std()
    df["volatility_20d"] = df["return_1d"].rolling(20).std()

    # Volume behavior — is trading activity unusually high or low?
    df["volume_change_5d"] = df["Volume"].pct_change(5)
    df["volume_ma_ratio"] = df["Volume"] / df["Volume"].rolling(20).mean()

    # Price position relative to recent range — near highs or lows?
    df["high_20d"] = df["High"].rolling(20).max()
    df["low_20d"] = df["Low"].rolling(20).min()
    df["price_position"] = (df["Close"] - df["low_20d"]) / (df["high_20d"] - df["low_20d"])

    # Distance from moving averages — how stretched is price from its trend?
    df["ma_20"] = df["Close"].rolling(20).mean()
    df["dist_from_ma20"] = (df["Close"] - df["ma_20"]) / df["ma_20"]

    feature_columns = [
        "return_1d", "return_5d", "return_10d",
        "volatility_10d", "volatility_20d",
        "volume_change_5d", "volume_ma_ratio",
        "price_position", "dist_from_ma20",
    ]
    return df[feature_columns]


def build_labels(price_history: pd.DataFrame, horizon_days: int = 5) -> pd.Series:
    """
    Label = REALIZED VOLATILITY over the next `horizon_days` days
    (absolute value of the future return, as a continuous target).

    Switched from binary threshold classification to regression: a
    continuous volatility magnitude is a richer, more tractable target
    than a hard yes/no threshold, and is more directly useful as an
    input to the Decision Synthesizer later ("expected volatility: X%"
    is more informative than a binary flag).
    """
    future_return = price_history["Close"].shift(-horizon_days) / price_history["Close"] - 1
    return future_return.abs()