"""
AI categorization service.

Keeps the AI-provider call isolated from views/models so it can be:
- mocked in tests
- swapped between providers (Anthropic / OpenAI) without touching business logic
- reused by both the receipt-upload flow and a manual "re-categorize" action
"""
import json
import logging
from dataclasses import dataclass

from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class CategorizationResult:
    category_name: str
    confidence: float
    is_anomaly: bool
    anomaly_reason: str = ""


CATEGORIZATION_PROMPT = """You are categorizing a business expense for a freelancer's bookkeeping app.

Expense details:
- Merchant: {merchant}
- Amount: {amount} {currency}
- Description: {description}
- Receipt text (if available): {receipt_text}

Known categories: {categories}

Respond ONLY with JSON in this exact shape, nothing else:
{{
  "category": "<one of the known categories, or a sensible new one>",
  "confidence": <float 0-1>,
  "is_anomaly": <true if amount/merchant looks unusual for this category, else false>,
  "anomaly_reason": "<short reason if is_anomaly else empty string>"
}}
"""


def categorize_expense(*, merchant: str, amount: str, currency: str,
                        description: str, receipt_text: str,
                        known_categories: list[str]) -> CategorizationResult:
    """
    Calls the configured AI provider to suggest a category for an expense.
    Falls back to a safe default if the API call or parsing fails, so a
    flaky AI call never blocks the user from saving an expense.
    """
    prompt = CATEGORIZATION_PROMPT.format(
        merchant=merchant or "unknown",
        amount=amount,
        currency=currency,
        description=description or "none provided",
        receipt_text=receipt_text[:2000] if receipt_text else "none",
        categories=", ".join(known_categories) or "none yet",
    )

    try:
        raw_response = _call_ai_provider(prompt)
        data = json.loads(raw_response)
        return CategorizationResult(
            category_name=data["category"],
            confidence=float(data["confidence"]),
            is_anomaly=bool(data.get("is_anomaly", False)),
            anomaly_reason=data.get("anomaly_reason", ""),
        )
    except Exception:
        logger.exception("AI categorization failed, falling back to Uncategorized")
        return CategorizationResult(category_name="Uncategorized", confidence=0.0, is_anomaly=False)


def _call_ai_provider(prompt: str) -> str:
    """
    Thin wrapper around the Anthropic API. Kept separate so it's the only
    function that needs mocking in unit tests, and the only place that
    changes if you switch providers.
    """
    import anthropic

    client = anthropic.Anthropic(api_key=settings.AI_API_KEY)
    response = client.messages.create(
        model=settings.AI_MODEL,
        max_tokens=300,
        messages=[{"role": "user", "content": prompt}],
    )
    return response.content[0].text
