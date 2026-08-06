import logging
from dataclasses import dataclass, field

import boto3
from django.conf import settings

logger = logging.getLogger(__name__)


@dataclass
class ReceiptExtractionResult:
    raw_text: str
    vendor_name: str = ""
    total_amount: str = ""
    transaction_date: str = ""
    line_items: list = field(default_factory=list)


def extract_receipt_data(file_bytes: bytes) -> ReceiptExtractionResult:

    try:
        region = getattr(settings, "AWS_S3_REGION_NAME", "eu-west-2")
        client = boto3.client("textract", region_name=region)
        response = client.analyze_expense(Document={"Bytes": file_bytes})
        return _parse_textract_response(response)
    except Exception:
        logger.exception("Receipt OCR failed, returning empty result")
        return ReceiptExtractionResult(raw_text="")


def _parse_textract_response(response: dict) -> ReceiptExtractionResult:
    vendor_name = ""
    total_amount = ""
    transaction_date = ""
    line_items = []
    text_fragments = []

    for doc in response.get("ExpenseDocuments", []):
        for field_group in doc.get("SummaryFields", []):
            field_type = field_group.get("Type", {}).get("Text", "")
            field_value = field_group.get("ValueDetection", {}).get("Text", "")
            if not field_value:
                continue
            text_fragments.append(f"{field_type}: {field_value}")

            if field_type == "VENDOR_NAME" and not vendor_name:
                vendor_name = field_value
            elif field_type == "TOTAL" and not total_amount:
                total_amount = field_value
            elif field_type == "INVOICE_RECEIPT_DATE" and not transaction_date:
                transaction_date = field_value

        for item_group in doc.get("LineItemGroups", []):
            for item in item_group.get("LineItems", []):
                item_fields = {
                    f.get("Type", {}).get("Text", ""): f.get("ValueDetection", {}).get("Text", "")
                    for f in item.get("LineItemExpenseFields", [])
                }
                description = item_fields.get("ITEM", "")
                price = item_fields.get("PRICE", "")
                if description:
                    line_items.append({"description": description, "price": price})
                    text_fragments.append(f"Item: {description} - {price}")

    return ReceiptExtractionResult(
        raw_text="\n".join(text_fragments),
        vendor_name=vendor_name,
        total_amount=total_amount,
        transaction_date=transaction_date,
        line_items=line_items,
    )
