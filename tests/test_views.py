from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status
from expenses.models import Category, Expense
from datetime import date
from dateutil.relativedelta import relativedelta
User = get_user_model()


class ExpenseAPITests(APITestCase):
    def setUp(self):
        self.alice = User.objects.create_user(username="alice", password="pass12345")
        self.bob = User.objects.create_user(username="bob", password="pass12345")
        self.category, _ = Category.objects.get_or_create(name="Software")

        self.alice_expense = Expense.objects.create(
            user=self.alice, category=self.category, amount=49.99,
            merchant="AWS", date_incurred=date.today(),
        )

    def test_unauthenticated_request_rejected(self):
        response = self.client.get("/api/expenses/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_user_only_sees_own_expenses(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.get("/api/expenses/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data["results"]), 0)

    def test_user_sees_own_expenses(self):
        self.client.force_authenticate(user=self.alice)
        response = self.client.get("/api/expenses/")
        self.assertEqual(len(response.data["results"]), 1)
        self.assertEqual(response.data["results"][0]["user"], self.alice.id)

    def test_create_expense_assigns_current_user(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.post("/api/expenses/", {
            "amount": "10.00",
            "merchant": "Tesco",
            "date_incurred": str(date.today()),
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        created = Expense.objects.get(merchant="Tesco")
        self.assertEqual(created.user, self.bob)

    def test_user_cannot_access_others_expense_directly(self):
        self.client.force_authenticate(user=self.bob)
        response = self.client.get(f"/api/expenses/{self.alice_expense.id}/")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)




class RegistrationTests(APITestCase):
    def test_register_creates_user(self):
        response = self.client.post("/api/auth/register/", {
            "username": "newuser",
            "email": "new@test.com",
            "password": "securepass123",
        })
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(User.objects.filter(username="newuser").exists())

    def test_register_password_too_short_rejected(self):
        response = self.client.post("/api/auth/register/", {
            "username": "newuser2",
            "password": "short",
        })
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)

class CategoryAPITests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="user", password="pass12345")
        self.category, _ = Category.objects.get_or_create(name="Software")

    def test_category_list_authenticated(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.get("/api/categories/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertGreaterEqual(len(response.data["results"]), 1)

    def test_category_list_unauthenticated(self):
        response = self.client.get("/api/categories/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        
    def test_category_create_authenticated(self):
        self.client.force_authenticate(user=self.user)
        response = self.client.post("/api/categories/", {"name": "Hardware"})
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(Category.objects.filter(name="Hardware").exists())
