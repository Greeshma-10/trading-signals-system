"""Manual smoke test — confirms both data sources work end to end."""
import logging

from app.price_client import PriceClient
from app.news_client import NewsClient

logging.basicConfig(level=logging.INFO)


def main() -> None:
    price_client = PriceClient()
    news_client = NewsClient()

    ticker = "AAPL"
    company_name = "Apple"

    history = price_client.get_history(ticker, output_size=30)
    print(f"\n--- Price history for {ticker} (last 5 days) ---")
    print(history.tail())

    latest = price_client.get_latest_price(ticker)
    if latest is not None:
        print(f"\nLatest price: ${latest:.2f}")
    else:
        print("\nLatest price: unavailable")

    articles = news_client.get_recent_news(company_name)
    print(f"\n--- Recent news for {company_name} ---")
    for a in articles[:5]:
        print(f"[{a['source']}] {a['title']}")


if __name__ == "__main__":
    main()
