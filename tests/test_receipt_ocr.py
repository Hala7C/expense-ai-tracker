from unittest.mock import patch
from expenses.services.receipt_ocr import extract_receipt_data


@patch("expenses.services.receipt_ocr.boto3.client")
def test_extract_receipt_data_happy_path(mock_boto_client):
    mock_client = mock_boto_client.return_value
    mock_client.analyze_expense.return_value = {
        "ExpenseDocuments": [
            {
                "SummaryFields": [
                    {"Type": {"Text": "VENDOR_NAME"}, "ValueDetection": {"Text": "Tesco"}},
                    {"Type": {"Text": "TOTAL"}, "ValueDetection": {"Text": "24.50"}},
                ],
                "LineItemGroups": [],
            }
        ]
    }

    result = extract_receipt_data(b"fake-image-bytes")

    assert result.vendor_name == "Tesco"
    assert result.total_amount == "24.50"
    assert "VENDOR_NAME: Tesco" in result.raw_text


@patch("expenses.services.receipt_ocr.boto3.client")
def test_extract_receipt_data_falls_back_on_error(mock_boto_client):
    mock_boto_client.return_value.analyze_expense.side_effect = Exception("Textract unavailable")

    result = extract_receipt_data(b"fake-image-bytes")

    assert result.raw_text == ""
    assert result.vendor_name == ""
