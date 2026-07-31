"""
Fetches recent news headlines for a company via NewsAPI's free tier.
"""
import logging
from datetime import datetime, timedelta

import requests

from app.config import settings

logger = logging.getLogger(__name__)


class NewsClient:
    def __init__(self) -> None:
        self.base_url = "https://newsapi.org/v2/everything"
        self.api_key = settings.newsapi_key

    def get_recent_news(self, company_name: str, days_back: int = 3, max_articles: int = 10) -> list[dict]:
        """
        Fetches recent news articles mentioning the company.

        Note: we search by company NAME (e.g. "Apple"), not ticker symbol
        ("AAPL") — NewsAPI's free tier does plain keyword search, and
        ticker symbols are frequently ambiguous or simply don't appear
        in article text the way company names do.
        """
        from_date = (datetime.now() - timedelta(days=days_back)).strftime("%Y-%m-%d")

        params = {
            "q": company_name,
            "from": from_date,
            "sortBy": "relevancy",
            "language": "en",
            "pageSize": max_articles,
            "apiKey": self.api_key,
        }

        logger.info(f"Fetching news for '{company_name}' since {from_date}")
        response = requests.get(self.base_url, params=params)
        response.raise_for_status()
        data = response.json()

        articles = [
            {
                "title": a["title"],
                "description": a.get("description", ""),
                "source": a["source"]["name"],
                "published_at": a["publishedAt"],
                "url": a["url"],
            }
            for a in data.get("articles", [])
        ]
        logger.info(f"Found {len(articles)} articles for '{company_name}'")
        return articles