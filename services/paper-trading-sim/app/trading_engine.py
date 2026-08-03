"""
Translates a synthesizer decision into an actual simulated trade,
applying an explicit, stated position-sizing policy.
"""
import logging
from datetime import datetime, timezone

from app.db import get_connection
from app.portfolio import get_current_holdings, get_current_cash

logger = logging.getLogger(__name__)

BASE_POSITION_SIZE = 5000.00  # dollars per full-confidence trade

CONFIDENCE_MULTIPLIER = {
    "Low": 0.0,     # never trade on low confidence
    "Medium": 0.5,
    "High": 1.0,
}


def execute_decision(ticker: str, decision: str, confidence: str, price: float, reasoning: str) -> dict:
    multiplier = CONFIDENCE_MULTIPLIER.get(confidence, 0.0)

    if multiplier == 0.0:
        return {"action": "NONE", "reason": f"Confidence '{confidence}' too low to act on"}

    holdings = get_current_holdings()
    already_holding = ticker in holdings

    if decision == "Buy":
        if already_holding:
            return {"action": "NONE", "reason": f"Already holding {ticker} — avoiding pyramiding into existing position"}

        position_size = BASE_POSITION_SIZE * multiplier
        cash = get_current_cash()
        if position_size > cash:
            return {"action": "NONE", "reason": "Insufficient cash for this position size"}

        shares = round(position_size / price, 4)
        return _record_trade(ticker, "BUY", shares, price, confidence, reasoning)

    elif decision == "Sell":
        if not already_holding:
            return {"action": "NONE", "reason": f"No position in {ticker} to sell (short-selling not supported)"}

        shares = holdings[ticker]
        return _record_trade(ticker, "SELL", shares, price, confidence, reasoning)

    else:  # Hold
        return {"action": "NONE", "reason": "Decision was Hold"}


def _record_trade(ticker: str, action: str, shares: float, price: float, confidence: str, reasoning: str) -> dict:
    total_value = round(shares * price, 2)
    conn = get_connection()
    conn.execute(
        """INSERT INTO trades (timestamp, ticker, action, shares, price, total_value, decision_confidence, reasoning)
           VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
        (datetime.now(timezone.utc).isoformat(), ticker, action, shares, price, total_value, confidence, reasoning),
    )
    conn.commit()
    conn.close()

    logger.info(f"Executed {action} {shares} shares of {ticker} @ ${price} (${total_value})")
    return {
        "action": action,
        "ticker": ticker,
        "shares": shares,
        "price": price,
        "total_value": total_value,
    }