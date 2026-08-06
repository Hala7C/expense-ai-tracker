from unittest.mock import patch, MagicMock
from expenses.services.receipt_ocr import extract_receipt_data


@patch("expenses.services.receipt_ocr.requests.post")
def test_extract_receipt_data_happy_path(mock_post):
    mock_response = MagicMock()
    mock_response.json.return_value = {
        "IsErroredOnProcessing": False,
        "ParsedResults": [{"ParsedText": "Tesco\nTotal: 24.50"}],
    }
    mock_response.raise_for_status = MagicMock()
    mock_post.return_value = mock_response

    result = extract_receipt_data(b"fake-image-bytes")

    assert "Tesco" in result.raw_text
    assert "24.50" in result.raw_text


@patch("expenses.services.receipt_ocr.requests.post")
def test_extract_receipt_data_falls_back_on_error(mock_post):
    mock_post.side_effect = Exception("OCR.space unavailable")

    result = extract_receipt_data(b"fake-image-bytes")

    assert result.raw_text == ""
