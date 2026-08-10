# Sentinel — Hybrid AI Trading Signal System

Sentinel is a daily-batch system that combines rule-based technical analysis, a trained ML model, and an LLM news-sentiment agent into a single synthesized Buy/Sell/Hold signal per stock — then executes that decision against a self-built paper-trading simulator and tracks real performance over time against a market benchmark.

> **This is a research and education project, not investment advice.** All trading is simulated with fake money against real market prices. No backtested or paper-traded result implies anything about future real-money performance, and nothing in this system or its output should be used to make real investment decisions.

---

## What it actually does

Once per day, after market close, for every ticker on a curated watchlist, Sentinel:

1. Fetches fresh price history and recent news
2. Runs three independent "analysts" over that data — a technical indicator engine, a trained ML volatility model, and an LLM sentiment agent
3. Synthesizes their outputs into a single decision (Buy / Sell / Hold) with a confidence level and explicit reasoning
4. Executes that decision as a simulated trade against a virtual $100,000 portfolio, at real market prices
5. Records a daily snapshot of portfolio value versus a simple buy-and-hold S&P 500 benchmark

Over time this produces a genuine, auditable track record — not a backtest fitted after the fact, but decisions made and logged in real time, day by day.

---

## Architecture

```
Scheduler (daily, after market close)
        │
        ▼
data-ingestion  ──►  Twelve Data (prices) + NewsAPI (headlines)
        │                    same-day cache to respect free-tier rate limits
        │
        ├──► technical-analysis   (RSI, MACD, moving average crossover — pure math)
        ├──► ml-prediction         (XGBoost volatility model, honestly evaluated)
        └──► sentiment-agent       (Bedrock/Nova reads news, scores sentiment)
                    │
                    ▼
        decision-synthesizer  (Bedrock/Nova — weighs all three, explicit about each one's reliability)
                    │
                    ▼
        paper-trading-sim  (event-sourced ledger, confidence-weighted position sizing)
                    │
                    ▼
        performance-tracker  (win rate, benchmark comparison, drawdown, Sharpe ratio)
```

Every box is an independent FastAPI microservice, callable over HTTP — no shared code imports between services, a deliberate architectural choice carried over from an earlier project after learning that lesson the hard way.

---

## The honest part: what each analyst is actually good for

This is the design decision the whole project turns on, so it's worth stating plainly rather than burying it:

| Analyst | What it measures | How reliable, honestly |
|---|---|---|
| **Technical** | RSI, MACD, 50/200-day moving average crossover | Deterministic and explainable, but blind to news/events |
| **ML (XGBoost)** | Predicted 5-day realized volatility, trained on engineered price/volume features with a strict **chronological** train/test split (no lookahead bias) | Rigorously evaluated: **R² ≈ 0.02 on held-out future data — essentially no improvement over a naive baseline.** This is treated as an honest, expected finding consistent with well-documented market efficiency, not a failure to fix. The Decision Synthesizer is explicitly instructed to treat this analyst's output as low-confidence, secondary context only |
| **Sentiment (LLM)** | Recent news headlines, read and scored by Amazon Nova via Bedrock | Genuinely useful — catches real events (earnings, lawsuits, product news) the other two are structurally blind to — but inherently noisy, and the prompt explicitly instructs the model not to manufacture false confidence |

The Decision Synthesizer's system prompt encodes all of this explicitly — it doesn't just receive three numbers, it receives instructions on how much to trust each one, and its reasoning is required to name where the analysts agreed or disagreed rather than silently averaging them.

---

## Tech stack

| Component | Tool | Why |
|---|---|---|
| Price data | Twelve Data (free tier) | Stable, documented REST API — switched to this after `yfinance`'s Yahoo Finance scraping proved unreliable (consent-wall SSL errors, a known widespread issue) |
| News data | NewsAPI (free tier) | Simple, reliable, email-only signup |
| Technical indicators | `pandas-ta` | RSI, MACD, moving averages |
| ML model | XGBoost (`scikit-learn` ecosystem) | Gradient boosting on engineered tabular features |
| LLM reasoning | Amazon Bedrock, Nova 2 Lite | Sentiment scoring and final decision synthesis |
| Paper trading | Self-built simulator (SQLite, event-sourced ledger) | Avoids broker KYC/personal-info requirements entirely; current state is always *derived* by replaying the immutable trade log, never separately mutated |
| Orchestration | Plain Python script, not a persistent service | Runs once daily — no reason to keep 24/7 compute running for a batch job |
| Services | FastAPI, one per responsibility | Independently testable, deployable, and debuggable |

---

## Design decisions worth knowing about

- **No real broker integration.** Paper trading is fully self-built rather than using a sandboxed broker API, specifically to avoid unnecessary KYC/personal-data collection for a research project. The trade-off: no validation against a real order-matching engine — an acceptable cost for this project's purpose.
- **Position sizing is confidence-weighted, not fixed.** Low confidence → no trade at all. Medium → half position size. High → full size. This is a real, stated strategy choice, not an implementation detail.
- **No short-selling.** A Sell decision on a ticker with no existing position is a correct no-op, not an error — the simulator does not support shorting.
- **The ML model's weak result was kept, not discarded or reframed.** Discarding an honest negative finding in favor of a better-looking number would defeat the actual point of building it rigorously in the first place.
- **Daily batch, not real-time.** Chosen deliberately for cost, realism (this isn't a high-frequency system), and to match a swing-trading style decision cadence rather than intraday noise.

---

## Current status

The full pipeline runs end to end: all 7 services healthy, a daily scheduler successfully processes the full watchlist (verified: 8/8 tickers on a clean run), executes real simulated trades, and records daily performance snapshots. The system is being run daily to accumulate genuine track-record history before any performance claims are made publicly — a single day's result is not a track record, and this README will be updated with real, dated performance numbers once enough history has accumulated.

## Running it locally

```bash
bash scripts/start_all.sh          # starts all 7 services, health-checks each
cd services/scheduler
python -m app.run_daily            # runs one full daily cycle
curl http://localhost:8015/portfolio | python3 -m json.tool
curl http://localhost:8016/performance | python3 -m json.tool
```

## What's not built yet

Cloud deployment (planned — same Terraform/ECS approach used for a prior project, deliberately deferred until more track-record data has accumulated locally), a proper dashboard/frontend, and short-selling support.