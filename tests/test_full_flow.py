import shutil
import tempfile
from unittest.mock import patch

from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import override_settings
from rest_framework import status
from rest_framework.test import APITestCase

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
class FullUserJourneyTest(APITestCase):
    """
    One test walking through the actual sequence a real user follows:
    register -> log in -> add an expense -> upload a receipt -> see it
    categorized. Unlike the rest of the suite, this deliberately does NOT
    reach into internals (no force_authenticate, no direct model creation
    for the user/expense) - every step goes through the real HTTP API,
    the same way the frontend does. The only things mocked are the actual
    third-party network calls (OCR, AI), since those are external
    services outside what this test is meant to verify.
    """

    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(TEMP_MEDIA_ROOT, ignore_errors=True)

    @patch("expenses.views.categorize_expense")
    @patch("expenses.views.extract_receipt_data")
    def test_register_to_categorized_expense_full_flow(self, mock_extract, mock_categorize):
        mock_extract.return_value = ReceiptExtractionResult(
            raw_text="Tesco Superstore\nMilk 1.20\nBread 1.50\nTotal: 2.70"
        )
        mock_categorize.return_value = CategorizationResult(
            category_name="Groceries", confidence=0.93, is_anomaly=False,
        )

        # --- Step 1: register ---
        register_response = self.client.post("/api/auth/register/", {
            "username": "newuser",
            "email": "newuser@test.com",
            "password": "securepass123",
        })
        self.assertEqual(register_response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="newuser").exists())

        # --- Step 2: log in - proves the account actually works, not just
        #     that it was created in the database ---
        login_response = self.client.post("/api/auth/token/", {
            "username": "newuser",
            "password": "securepass123",
        })
        self.assertEqual(login_response.status_code, status.HTTP_200_OK)
        access_token = login_response.data["access"]
        self.assertTrue(access_token)

        self.client.credentials(HTTP_AUTHORIZATION=f"Bearer {access_token}")

        # --- Step 3: create an expense ---
        expense_response = self.client.post("/api/expenses/", {
            "amount": "2.70",
            "merchant": "Tesco",
            "date_incurred": "2026-08-01",
        })
        self.assertEqual(expense_response.status_code, status.HTTP_201_CREATED)
        expense_id = expense_response.data["id"]
        self.assertIsNone(expense_response.data["ai_suggested_category"])

        # --- Step 4: upload a receipt for that expense ---
        receipt_file = SimpleUploadedFile(
            "receipt.jpg", b"fake receipt image bytes", content_type="image/jpeg"
        )
        receipt_response = self.client.post("/api/receipts/", {
            "expense": expense_id,
            "file": receipt_file,
        }, format="multipart")
        self.assertEqual(receipt_response.status_code, status.HTTP_201_CREATED)

        mock_extract.assert_called_once()

        # --- Step 5: manually trigger categorization, same as the
        #     frontend's "Categorize with AI" button would ---
        categorize_response = self.client.post(f"/api/expenses/{expense_id}/categorize/")
        self.assertEqual(categorize_response.status_code, status.HTTP_200_OK)

        mock_categorize.assert_called_once()
        _, kwargs = mock_categorize.call_args
        self.assertIn("Tesco Superstore", kwargs["receipt_text"])

        # --- Step 6: fetch the expense fresh, the way the frontend
        #     dashboard would after the categorize call resolves, and
        #     confirm the category genuinely stuck ---
        final_response = self.client.get(f"/api/expenses/{expense_id}/")
        self.assertEqual(final_response.status_code, status.HTTP_200_OK)
        self.assertEqual(final_response.data["ai_suggested_category_name"], "Groceries")
        self.assertEqual(final_response.data["ai_confidence"], 0.93)
        self.assertIsNotNone(final_response.data["receipt"])