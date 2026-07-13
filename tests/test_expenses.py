from django.contrib.auth import get_user_model
from django.test import TestCase
from expenses.models import Category, Expense
from datetime import date

User = get_user_model()

class ExpenseModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass123")
        self.category = Category.objects.create(name="Software")

    def test_expense_creation(self):
        expense = Expense.objects.create(
            user=self.user, category=self.category,
            amount=49.99, merchant="AWS",
            date_incurred=date.today(),
        )
        self.assertEqual(expense.status, Expense.Status.PENDING_REVIEW)
        self.assertEqual(str(expense), "AWS - 49.99 GBP")

    def test_expense_requires_user(self):
        with self.assertRaises(Exception):
            Expense.objects.create(amount=10, date_incurred=date.today())