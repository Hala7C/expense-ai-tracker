import shutil
import tempfile
from datetime import date
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

from expenses.models import Category, Expense, Receipt
from expenses.services.ai_categorizer import CategorizationResult
from expenses.services.receipt_ocr import ReceiptExtractionResult

User = get_user_model()

TEMP_MEDIA_ROOT = tempfile.mkdtemp()


@override_settings(
    MEDIA_ROOT=TEMP_MEDIA_ROOT,
    STORAGES={
        "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
        "staticfiles": {"BACKEND": "django.contrib.staticfiles.storage.StaticFilesStorage"},
    },
)
class ReceiptUploadBehaviorTests(APITestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    def setUp(self):
        self.user = User.objects.create_user(username="alice", password="pass12345")
        self.category, _ = Category.objects.get_or_create(name="Software")
        self.expense = Expense.objects.create(
            user=self.user, category=self.category,
            amount=49.99, merchant="AWS", date_incurred=date.today(),
        )
        self.client.force_authenticate(user=self.user)

    def _upload(self, filename="receipt.jpg", content=b"fake receipt bytes"):
        file_obj = SimpleUploadedFile(filename, content, content_type="image/jpeg")
        return self.client.post(
            "/api/receipts/", {"expense": self.expense.id, "file": file_obj}, format="multipart"
        )

    # --- replace behavior (unchanged from before) ---

    @patch("expenses.views.extract_receipt_data")
    def test_second_upload_replaces_first_receipt(self, mock_extract):
        mock_extract.return_value = ReceiptExtractionResult(raw_text="")

        first_response = self._upload(filename="first.jpg")
        self.assertEqual(first_response.status_code, status.HTTP_201_CREATED)
        first_receipt_id = first_response.data["id"]

        second_response = self._upload(filename="second.jpg")
        self.assertEqual(second_response.status_code, status.HTTP_201_CREATED)
        second_receipt_id = second_response.data["id"]

        self.assertEqual(Receipt.objects.filter(expense=self.expense).count(), 1)
        remaining = Receipt.objects.get(expense=self.expense)
        self.assertEqual(remaining.id, second_receipt_id)
        self.assertNotEqual(remaining.id, first_receipt_id)
        self.assertIn("second", remaining.file.name)

    # --- Test 1: upload runs OCR and stores the result - nothing more ---

    @patch("expenses.views.categorize_expense")
    @patch("expenses.views.extract_receipt_data")
    def test_receipt_upload_runs_ocr_and_stores_text(self, mock_extract, mock_categorize):
        mock_extract.return_value = ReceiptExtractionResult(raw_text="Tesco\nTotal: 12.50")

        response = self._upload()
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

        mock_extract.assert_called_once()

        receipt = Receipt.objects.get(expense=self.expense)
        self.assertEqual(receipt.raw_extracted_text, "Tesco\nTotal: 12.50")

        # Categorization is a deliberately separate, manually-triggered
        # action - uploading a receipt should NOT call it automatically.
        mock_categorize.assert_not_called()

    # --- Test 2: the manual /categorize/ action picks up OCR text when available ---

    @patch("expenses.views.categorize_expense")
    @patch("expenses.views.extract_receipt_data")
    def test_categorize_action_uses_previously_extracted_receipt_text(self, mock_extract, mock_categorize):
        # First, upload a receipt (OCR runs, text gets stored - proven by
        # the test above, so we just need it stored here as a precondition).
        mock_extract.return_value = ReceiptExtractionResult(raw_text="Tesco\nTotal: 12.50")
        upload_response = self._upload()
        self.assertEqual(upload_response.status_code, status.HTTP_201_CREATED)

        # Now separately trigger categorization, the way the "Categorize
        # with AI" button actually does.
        mock_categorize.return_value = CategorizationResult(
            category_name="Groceries", confidence=0.88, is_anomaly=False,
        )

        categorize_response = self.client.post(f"/api/expenses/{self.expense.id}/categorize/")
        self.assertEqual(categorize_response.status_code, status.HTTP_200_OK)

        mock_categorize.assert_called_once()
        _, kwargs = mock_categorize.call_args
        # Proves the previously-stored OCR text is what actually got used,
        # not just that categorize_expense was called with SOMETHING.
        self.assertEqual(kwargs["receipt_text"], "Tesco\nTotal: 12.50")

        self.expense.refresh_from_db()
        self.assertEqual(self.expense.ai_suggested_category.name, "Groceries")