from django.contrib.auth import get_user_model
from django.test import TestCase
from django.core.files.uploadedfile import SimpleUploadedFile
from rest_framework.exceptions import ValidationError
from datetime import date

from expenses.models import Category, Expense
from expenses.serializers import ReceiptSerializer

User = get_user_model()


class FakeRequest:
    def __init__(self, user):
        self.user = user


class ReceiptSerializerTests(TestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice", password="pass12345")
        self.bob = User.objects.create_user(username="bob", password="pass12345")
        self.category, _ = Category.objects.get_or_create(name="Software")

        self.alice_expense = Expense.objects.create(
            user=self.alice, category=self.category,
            amount=49.99, merchant="AWS", date_incurred=date.today(),
        )

    def _build_serializer(self, expense_id, user):
        fake_file = SimpleUploadedFile(
            "receipt.jpg", b"fake receipt image bytes", content_type="image/jpeg"
        )
        return ReceiptSerializer(
            data={"expense": expense_id, "file": fake_file},
            context={"request": FakeRequest(user)},
        )

    def test_rejects_receipt_for_another_users_expense(self):
        # bob trying to attach a receipt to alice's expense
        serializer = self._build_serializer(self.alice_expense.id, self.bob)

        self.assertFalse(serializer.is_valid())
        self.assertIn("expense", serializer.errors)

    def test_rejects_with_raise_exception(self):
        # same scenario, but proving it raises rather than just failing silently
        serializer = self._build_serializer(self.alice_expense.id, self.bob)

        with self.assertRaises(ValidationError):
            serializer.is_valid(raise_exception=True)

    def test_allows_receipt_for_own_expense(self):
        # alice attaching a receipt to her own expense - should pass validation
        serializer = self._build_serializer(self.alice_expense.id, self.alice)

        self.assertTrue(serializer.is_valid(), serializer.errors)