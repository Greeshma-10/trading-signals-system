"""
Daily orchestration script: for every ticker on the watchlist, gets a
synthesized decision, executes it against the paper-trading simulator,
logs the outcome, then takes a single portfolio snapshot at the end.

Meant to run once per day, after market close — either manually,
via cron, or (once deployed) via a scheduled AWS task.
"""
import json
import logging
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

from app.watchlist import WATCHLIST

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)

DECISION_SYNTHESIZER_URL = "http://localhost:8014"
PAPER_TRADING_URL = "http://localhost:8015"
PERFORMANCE_TRACKER_URL = "http://localhost:8016"

RUN_LOG_PATH = Path(__file__).parent.parent / "daily_run_logs.jsonl"


def process_ticker(ticker: str, company_name: str) -> dict:
    """Gets a decision and executes it, returning a full record of what happened — for audit/logging."""
    try:
        decide_resp = requests.get(
            f"{DECISION_SYNTHESIZER_URL}/decide/{ticker}",
            params={"company_name": company_name},
            timeout=90,
        )
        decide_resp.raise_for_status()
        result = decide_resp.json()
        decision = result["decision"]

        execute_resp = requests.post(
            f"{PAPER_TRADING_URL}/execute",
            json={
                "ticker": ticker,
                "decision": decision["decision"],
                "confidence": decision["confidence"],
                "reasoning": decision["reasoning"],
            },
            timeout=60,
        )
        execute_resp.raise_for_status()
        execution_result = execute_resp.json()

        return {
            "ticker": ticker,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "technical_score": result["technical"]["combined_technical_score"],
            "sentiment_score": result["sentiment"]["sentiment_score"],
            "decision": decision["decision"],
            "confidence": decision["confidence"],
            "reasoning": decision["reasoning"],
            "execution": execution_result,
            "status": "success",
        }
    except Exception as e:
        logger.error(f"Failed processing {ticker}: {e}")
        return {
            "ticker": ticker,
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "status": "error",
            "error": str(e),
        }


def main() -> None:
    logger.info(f"Starting daily run for {len(WATCHLIST)} tickers")
    run_results = []

    for entry in WATCHLIST:
        ticker, company_name = entry["ticker"], entry["company_name"]
        logger.info(f"Processing {ticker} ({company_name})...")
        result = process_ticker(ticker, company_name)
        run_results.append(result)

        if result["status"] == "success":
            logger.info(
                f"  -> {result['decision']} ({result['confidence']}) | "
                f"Execution: {result['execution'].get('action', 'NONE')}"
            )
        else:
            logger.warning(f"  -> FAILED: {result.get('error')}")

        # Small pause between tickers to be gentle on rate-limited free-tier
        # APIs (NewsAPI, Twelve Data) — a real, deliberate design choice,
        # not an accident
        time.sleep(8)

    # Persist every run's full detail as an audit trail — one line per ticker,
    # appended to a growing log file. This becomes real, inspectable history
    # for the dashboard and for explaining "why did the system do X on day Y."
    with open(RUN_LOG_PATH, "a") as f:
        for result in run_results:
            f.write(json.dumps(result) + "\n")

    # Take the daily portfolio snapshot AFTER all trades for the day are done
    try:
        snapshot_resp = requests.post(f"{PERFORMANCE_TRACKER_URL}/snapshot", timeout=90)
        snapshot_resp.raise_for_status()
        logger.info(f"Snapshot recorded: {snapshot_resp.json()}")
    except Exception as e:
        logger.error(f"Failed to record snapshot: {e}")

    successful = sum(1 for r in run_results if r["status"] == "success")
    logger.info(f"Daily run complete: {successful}/{len(WATCHLIST)} tickers processed successfully")


if __name__ == "__main__":
    main()