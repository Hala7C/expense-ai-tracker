"""
Example test showing how to unit-test the AI integration without hitting
the real API - mock _call_ai_provider and assert on the parsed result.
Run with: pytest tests/test_ai_categorizer.py
"""
from unittest.mock import patch
from expenses.services.ai_categorizer import categorize_expense


@patch("expenses.services.ai_categorizer._call_ai_provider")
def test_categorize_expense_happy_path(mock_call):
    mock_call.return_value = (
        '{"category": "Software", "confidence": 0.92, '
        '"is_anomaly": false, "anomaly_reason": ""}'
    )

    result = categorize_expense(
        merchant="AWS",
        amount="45.20",
        currency="GBP",
        description="Monthly hosting",
        receipt_text="",
        known_categories=["Software", "Travel"],
    )

    assert result.category_name == "Software"
    assert result.confidence == 0.92
    assert result.is_anomaly is False


@patch("expenses.services.ai_categorizer._call_ai_provider")
def test_categorize_expense_falls_back_on_error(mock_call):
    mock_call.side_effect = Exception("API timeout")

    result = categorize_expense(
        merchant="Unknown", amount="10.00", currency="GBP",
        description="", receipt_text="", known_categories=[],
    )

    assert result.category_name == "Uncategorized"
    assert result.confidence == 0.0
