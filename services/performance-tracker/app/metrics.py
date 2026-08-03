"""
Computes performance metrics from the trade ledger and snapshot history:
win rate on closed round-trips, and standard risk-adjusted stats from
the daily equity curve.
"""
import logging
from statistics import mean, stdev

from app.db import get_trading_connection, get_snapshot_connection

logger = logging.getLogger(__name__)


def compute_win_rate() -> dict:
    """
    Matches BUY trades to their corresponding later SELL of the same
    ticker (FIFO — first bought, first sold, since this simulator only
    holds one position per ticker at a time) and computes profit/loss
    per completed round-trip.
    """
    conn = get_trading_connection()
    trades = conn.execute("SELECT * FROM trades ORDER BY timestamp ASC").fetchall()
    conn.close()

    open_buys: dict[str, list[dict]] = {}
    completed_trades = []

    for trade in trades:
        ticker = trade["ticker"]
        if trade["action"] == "BUY":
            open_buys.setdefault(ticker, []).append(dict(trade))
        elif trade["action"] == "SELL":
            if ticker in open_buys and open_buys[ticker]:
                buy = open_buys[ticker].pop(0)
                profit = trade["total_value"] - buy["total_value"]
                profit_pct = round(profit / buy["total_value"] * 100, 2)
                completed_trades.append({
                    "ticker": ticker,
                    "buy_price": buy["price"],
                    "sell_price": trade["price"],
                    "profit": round(profit, 2),
                    "profit_pct": profit_pct,
                    "buy_date": buy["timestamp"][:10],
                    "sell_date": trade["timestamp"][:10],
                })

    if not completed_trades:
        return {"completed_trades": 0, "win_rate_pct": None, "trades": []}

    winning = [t for t in completed_trades if t["profit"] > 0]
    win_rate = round(len(winning) / len(completed_trades) * 100, 1)

    return {
        "completed_trades": len(completed_trades),
        "win_rate_pct": win_rate,
        "average_profit_pct": round(mean(t["profit_pct"] for t in completed_trades), 2),
        "trades": completed_trades,
    }


def compute_equity_curve_metrics() -> dict:
    """
    Computes risk-adjusted metrics from the daily snapshot history:
    total return, max drawdown, and a simplified Sharpe ratio.
    """
    conn = get_snapshot_connection()
    snapshots = conn.execute("SELECT * FROM daily_snapshots ORDER BY date ASC").fetchall()
    conn.close()

    if len(snapshots) < 2:
        return {"error": "Need at least 2 daily snapshots to compute equity curve metrics — run the daily snapshot job for a few more days"}

    values = [row["portfolio_total_value"] for row in snapshots]
    benchmark_values = [row["benchmark_total_value"] for row in snapshots]

    total_return_pct = round((values[-1] - values[0]) / values[0] * 100, 2)
    benchmark_return_pct = round((benchmark_values[-1] - benchmark_values[0]) / benchmark_values[0] * 100, 2)

    # Max drawdown: largest peak-to-trough decline in the equity curve
    peak = values[0]
    max_drawdown = 0.0
    for v in values:
        peak = max(peak, v)
        drawdown = (peak - v) / peak
        max_drawdown = max(max_drawdown, drawdown)

    # Daily returns, for a simplified Sharpe ratio (assumes 0% risk-free rate,
    # a deliberate simplification worth stating — real Sharpe uses a real
    # risk-free rate benchmark like T-bill yield)
    daily_returns = [(values[i] - values[i-1]) / values[i-1] for i in range(1, len(values))]
    sharpe = None
    if len(daily_returns) >= 2 and stdev(daily_returns) > 0:
        sharpe = round((mean(daily_returns) / stdev(daily_returns)) * (252 ** 0.5), 2)  # annualized

    return {
        "total_return_pct": total_return_pct,
        "benchmark_return_pct": benchmark_return_pct,
        "alpha_pct": round(total_return_pct - benchmark_return_pct, 2),
        "max_drawdown_pct": round(max_drawdown * 100, 2),
        "sharpe_ratio": sharpe,
        "days_tracked": len(snapshots),
    }