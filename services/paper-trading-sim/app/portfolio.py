"""
Computes current portfolio state (cash, holdings, total value) by
replaying the trade ledger — never stores this as separately mutated
state, so it can never drift out of sync with the actual trade history.
"""
from app.db import get_connection, STARTING_CASH


def get_current_holdings() -> dict[str, float]:
    """Returns {ticker: shares_held} for every ticker with a nonzero position."""
    conn = get_connection()
    rows = conn.execute("SELECT ticker, action, shares FROM trades").fetchall()
    conn.close()

    holdings: dict[str, float] = {}
    for row in rows:
        delta = row["shares"] if row["action"] == "BUY" else -row["shares"]
        holdings[row["ticker"]] = holdings.get(row["ticker"], 0) + delta

    return {ticker: shares for ticker, shares in holdings.items() if shares > 0.0001}


def get_current_cash() -> float:
    conn = get_connection()
    rows = conn.execute("SELECT action, total_value FROM trades").fetchall()
    conn.close()

    cash = STARTING_CASH
    for row in rows:
        cash += row["total_value"] if row["action"] == "SELL" else -row["total_value"]
    return round(cash, 2)


def get_portfolio_summary(current_prices: dict[str, float]) -> dict:
    """
    current_prices must be supplied by the caller (fetched fresh from
    data-ingestion) — this module has no knowledge of market data, only
    of the trade ledger, keeping its responsibility single and clear.
    """
    holdings = get_current_holdings()
    cash = get_current_cash()

    holdings_value = 0.0
    holdings_detail = {}
    for ticker, shares in holdings.items():
        price = current_prices.get(ticker, 0.0)
        value = round(shares * price, 2)
        holdings_value += value
        holdings_detail[ticker] = {"shares": shares, "current_price": price, "value": value}

    total_value = round(cash + holdings_value, 2)
    total_return_pct = round((total_value - STARTING_CASH) / STARTING_CASH * 100, 2)

    return {
        "cash": cash,
        "holdings": holdings_detail,
        "holdings_value": round(holdings_value, 2),
        "total_value": total_value,
        "starting_value": STARTING_CASH,
        "total_return_pct": total_return_pct,
    }