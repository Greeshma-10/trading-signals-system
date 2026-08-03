"""
Synthesizes technical, ML, and sentiment analyst outputs into a final
Buy/Sell/Hold decision with confidence and reasoning — same architectural
role as the Portfolio Manager in the Meridian project, applied to
timing decisions instead of investment theses.
"""
import json
import logging

from app.llm_client import NovaClient

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """You are the Decision Synthesizer for a systematic trading signal system. \
You receive three independent analyst inputs and must weigh them into a single decision.

IMPORTANT CONTEXT ABOUT YOUR INPUTS' RELIABILITY:
- The TECHNICAL analyst is a deterministic, rule-based signal (RSI/MACD/moving averages) — \
generally reliable for what it measures, but blind to news/events.
- The ML analyst's model has been honestly evaluated and shows only marginal predictive power \
above a naive baseline (R² ~0.02) — treat its output as a LOW-CONFIDENCE secondary signal only, \
never as a primary driver of your decision.
- The SENTIMENT analyst reads real recent news — genuinely useful for catching events the other \
two are blind to, but news sentiment is inherently noisy and markets often partially price in \
public news already.

This is a PAPER TRADING research system, not investment advice. Your output will never be \
presented to anyone as financial advice.

Return ONLY valid JSON in this exact format:
{
  "decision": "Buy" | "Sell" | "Hold",
  "confidence": "Low" | "Medium" | "High",
  "reasoning": "<2-4 sentences explaining how you weighed the three inputs, explicitly noting \
any disagreement between them and why you resolved it the way you did>"
}"""


def _strip_markdown_fences(raw: str) -> str:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = cleaned.split("```")[1]
        if cleaned.startswith("json"):
            cleaned = cleaned[4:]
    return cleaned.strip()


class DecisionSynthesizer:
    def __init__(self) -> None:
        self.client = NovaClient()

    def synthesize(self, ticker: str, technical: dict, ml_prediction: dict, sentiment: dict) -> dict:
        user_message = f"""Ticker: {ticker}

TECHNICAL ANALYSIS:
{json.dumps(technical, indent=2)}

ML VOLATILITY PREDICTION:
{json.dumps(ml_prediction, indent=2)}

SENTIMENT ANALYSIS:
{json.dumps(sentiment, indent=2)}

Synthesize these into a final decision."""

        raw_response = self.client.generate(SYSTEM_PROMPT, user_message, max_tokens=500)
        cleaned = _strip_markdown_fences(raw_response)

        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            logger.warning(f"Failed to parse synthesizer output: {raw_response[:200]}")
            return {"decision": "Hold", "confidence": "Low", "reasoning": "Synthesis failed to parse — defaulting to Hold."}