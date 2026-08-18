from django.contrib.auth import get_user_model
from django.test import TestCase
from expenses.models import Category, Expense
from datetime import date
from django.core.exceptions import ValidationError

User = get_user_model()

class ExpenseModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="testuser", password="testpass123")
        self.category = Category.objects.update_or_create(name="Software")[0]

    def test_expense_creation(self):
        expense = Expense.objects.update_or_create(
            user=self.user, category=self.category,
            amount=49.99, merchant="AWS",
            date_incurred=date.today(),
        )[0]
        self.assertEqual(expense.status, Expense.Status.PENDING_REVIEW)
        self.assertEqual(str(expense), "AWS - 49.99 GBP")

    def test_expense_requires_user(self):
        with self.assertRaises(Exception):
            Expense.objects.create(amount=10, date_incurred=date.today())


    def test_future_date_incurred(self):
        future_date = date.today().replace(year=date.today().year + 1)
        expense = Expense(
            user=self.user, category=self.category,
            amount=20, merchant="Future Merchant",
            date_incurred=future_date,
        )
        with self.assertRaises(ValidationError):
            expense.full_clean()

    def test_category_unique_constraint(self):
        with self.assertRaises(Exception):
            Category.objects.create(name="Software")  
    

