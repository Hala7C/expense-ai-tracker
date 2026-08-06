
import logging
from dataclasses import dataclass, field

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class ReceiptExtractionResult:
    raw_text: str
    vendor_name: str = ""       # left blank - OCR.space doesn't structure this
    total_amount: str = ""      # left blank - same reason
    transaction_date: str = ""  # left blank - same reason
    line_items: list = field(default_factory=list)


def extract_receipt_data(file_bytes: bytes, filename: str = "receipt.jpg") -> ReceiptExtractionResult:
    """
    Sends receipt image bytes to OCR.space and returns the extracted text.
    Fails soft (empty result) rather than raising - a failed OCR call
    should never block the receipt upload itself from succeeding, same
    reasoning as the AI categorizer's fallback behavior.
    """
    try:
        response = requests.post(
            "https://api.ocr.space/parse/image",
            files={"file": (filename, file_bytes)},
            data={
                "apikey": settings.OCR_SPACE_API_KEY,
                "language": "eng",
                "isOverlayRequired": False,
                "OCREngine": 2,  # engine 2 handles receipts/varied fonts better than the default
            },
            timeout=30,
        )
        response.raise_for_status()
        data = response.json()

        if data.get("IsErroredOnProcessing"):
            logger.error("OCR.space error: %s", data.get("ErrorMessage"))
            return ReceiptExtractionResult(raw_text="")

        parsed_results = data.get("ParsedResults", [])
        raw_text = parsed_results[0].get("ParsedText", "") if parsed_results else ""
        return ReceiptExtractionResult(raw_text=raw_text.strip())

    except Exception:
        logger.exception("Receipt OCR failed, returning empty result")
        return ReceiptExtractionResult(raw_text="")
