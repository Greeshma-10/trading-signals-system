"""
Computes technical indicators (RSI, MACD, moving average crossover)
from price history and produces a single normalized "technical score"
summarizing all three — this is one of the three inputs the Decision
Synthesizer agent will weigh, alongside the ML and sentiment analysts.
"""
import logging

import pandas as pd
import pandas_ta as ta

logger = logging.getLogger(__name__)


def compute_indicators(price_history: pd.DataFrame) -> dict:
    """
    Given a DataFrame with a 'Close' column (indexed by date), computes
    RSI, MACD, and moving average crossover signals, returning both the
    raw values and a normalized score in [-1, 1] per indicator
    (-1 = strongly bearish, +1 = strongly bullish).
    """
    if len(price_history) < 50:
        logger.warning("Insufficient history for reliable indicators (need 50+ days)")
        return {"error": "insufficient_history"}

    close = price_history["Close"]

    # RSI: below 30 = oversold (bullish signal), above 70 = overbought (bearish signal)
    rsi = ta.rsi(close, length=14)
    latest_rsi = float(rsi.iloc[-1])
    if latest_rsi < 30:
        rsi_score = (30 - latest_rsi) / 30  # scales up to +1 as RSI approaches 0
    elif latest_rsi > 70:
        rsi_score = -(latest_rsi - 70) / 30  # scales down to -1 as RSI approaches 100
    else:
        rsi_score = 0.0

    # MACD: positive histogram (MACD line above signal line) = bullish momentum
    macd_df = ta.macd(close, fast=12, slow=26, signal=9)
    macd_histogram = macd_df.iloc[-1]["MACDh_12_26_9"]
    # Normalize by recent price level so the score is comparable across stocks
    # of very different price magnitudes (a $5 histogram means very different
    # things for a $10 stock vs a $500 stock)
    macd_score = max(-1.0, min(1.0, float(macd_histogram) / (close.iloc[-1] * 0.02)))

    # Moving average crossover: 50-day vs 200-day
    ma_score = 0.0
    if len(close) >= 200:
        ma50 = close.rolling(50).mean().iloc[-1]
        ma200 = close.rolling(200).mean().iloc[-1]
        ma_score = max(-1.0, min(1.0, float((ma50 - ma200) / ma200) * 10))
    else:
        logger.info("Fewer than 200 days of history — skipping long moving average crossover")

    # Combined score: simple average of the three, weighted equally.
    # This is a deliberately simple aggregation — the Decision Synthesizer
    # (an LLM) will do the more nuanced weighing later, using this as one input.
    combined_score = round((rsi_score + macd_score + ma_score) / 3, 3)

    return {
        "rsi": round(latest_rsi, 2),
        "rsi_score": round(rsi_score, 3),
        "macd_histogram": round(float(macd_histogram), 4),
        "macd_score": round(macd_score, 3),
        "ma_score": round(ma_score, 3),
        "combined_technical_score": combined_score,
    }