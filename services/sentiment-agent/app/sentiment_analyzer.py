"""
Analyzes recent news for a ticker and produces a structured sentiment
assessment: a numeric score, specific cited events, and honest
reasoning about how much weight this signal deserves.
"""
import json
import logging

from app.llm_client import NovaClient

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are a News Sentiment Analyst for a trading signal system. \
Given recent news headlines about a company, assess the near-term sentiment.

Be honest about uncertainty: news sentiment is a noisy signal, and markets often \
partially price in public news already. Do not manufacture confidence you don't have.

Return ONLY valid JSON in this exact format, no other text:
{
  "sentiment_score": <float from -1.0 (very bearish) to 1.0 (very bullish), 0.0 if genuinely neutral/mixed>,
  "confidence": "<Low, Medium, or High>",
  "key_events": ["<specific event 1>", "<specific event 2>", ...],
  "reasoning": "<2-3 sentences explaining the score, citing specific headlines>"
}

If there is no meaningfully relevant recent news, return sentiment_score 0.0, \
confidence "Low", empty key_events, and say so directly in reasoning."""


def _strip_markdown_fences(raw: str) -> str:
    """Nova sometimes wraps JSON in markdown code fences despite instructions not to."""
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    return cleaned.strip()


class SentimentAnalyzer:
    def __init__(self) -> None:
        self.client = NovaClient()

    def analyze(self, ticker: str, articles: list[dict]) -> dict:
        if not articles:
            return {
                "sentiment_score": 0.0,
                "confidence": "Low",
                "key_events": [],
                "reasoning": "No recent news articles found for this ticker.",
            }

        headlines_text = "\n".join(
            f"- [{a['source']}, {a['published_at'][:10]}] {a['title']}: {a.get('description', '')}"
            for a in articles
        )
        user_message = f"Ticker: {ticker}\n\nRecent headlines:\n{headlines_text}"

        raw_response = self.client.generate(SYSTEM_PROMPT, user_message)
        cleaned = _strip_markdown_fences(raw_response)

        try:
            result = json.loads(cleaned)
            return result
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse sentiment output: {raw_response[:200]}")
            return {
                "sentiment_score": 0.0,
                "confidence": "Low",
                "key_events": [],
                "reasoning": "Sentiment analysis failed to parse — treating as neutral.",
            }