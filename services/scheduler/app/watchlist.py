"""
The tickers Sentinel actively monitors and trades. Deliberately a small,
explicit list — not a broad market scan — since each ticker costs real
API calls (NewsAPI, Bedrock) per run, and clarity about scope matters
for an honest resume story ("monitors a curated watchlist," not
"monitors the entire market").
"""

WATCHLIST = [
    {"ticker": "AAPL", "company_name": "Apple"},
    {"ticker": "MSFT", "company_name": "Microsoft"},
    {"ticker": "NVDA", "company_name": "Nvidia"},
    {"ticker": "TSLA", "company_name": "Tesla"},
    {"ticker": "META", "company_name": "Meta"},
    {"ticker": "AMZN", "company_name": "Amazon"},
    {"ticker": "GOOGL", "company_name": "Google"},
    {"ticker": "JPM", "company_name": "JPMorgan"},
]