from datetime import date
from decimal import Decimal
from unittest.mock import patch

from dateutil.relativedelta import relativedelta
from django.contrib.auth import get_user_model
from rest_framework import status
from rest_framework.test import APITestCase

from expenses.models import Category, Expense
from expenses.views import MonthlyReportViewSet

User = get_user_model()


class ReportsTests(APITestCase):
    def setUp(self):
        self.user = User.objects.create_user(username="alice", password="pass12345")
        self.groceries, _ = Category.objects.get_or_create(name="Groceries")
        self.software, _ = Category.objects.get_or_create(name="Software")
        self.client.force_authenticate(user=self.user)

    def test_summary_returns_correct_total_for_given_month(self):
        today = date.today()

        Expense.objects.create(
            user=self.user, category=self.groceries, amount=Decimal("30.00"),
            merchant="Tesco", date_incurred=today,
        )
        Expense.objects.create(
            user=self.user, category=self.software, amount=Decimal("15.50"),
            merchant="AWS", date_incurred=today,
        )
        last_month = today - relativedelta(months=1)
        Expense.objects.create(
            user=self.user, category=self.groceries, amount=Decimal("100.00"),
            merchant="Old purchase", date_incurred=last_month,
        )

        response = self.client.get(
            f"/api/reports/summary/?year={today.year}&month={today.month}"
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(Decimal(str(response.data["total_spent"])), Decimal("45.50"))

        breakdown_by_category = {
            row["category__name"]: row["total"] for row in response.data["breakdown_by_category"]
        }
        self.assertEqual(breakdown_by_category.get("Groceries"), 30.00)
        self.assertEqual(breakdown_by_category.get("Software"), 15.50)

    def test_summary_defaults_to_current_month_with_no_query_params(self):
        today = date.today()
        Expense.objects.create(
            user=self.user, category=self.groceries, amount=Decimal("20.00"),
            merchant="Tesco", date_incurred=today,
        )

        response = self.client.get("/api/reports/summary/")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["year"], today.year)
        self.assertEqual(response.data["month"], today.month)
        self.assertEqual(Decimal(str(response.data["total_spent"])), Decimal("20.00"))


    def test_history_returns_right_number_of_months_oldest_first(self):
        response = self.client.get("/api/reports/history/?months=3")

        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 3)

        today = date.today().replace(day=1)
        expected_months = [
            (today - relativedelta(months=2)),
            (today - relativedelta(months=1)),
            today,
        ]

        for entry, expected in zip(response.data, expected_months):
            self.assertEqual(entry["year"], expected.year)
            self.assertEqual(entry["month"], expected.month)

        # The last entry must be the current month specifically - the
        # ordering check above proves relative order, this proves the
        # sequence actually ends where it should, not just internally
        # consistent but shifted.
        self.assertEqual(response.data[-1]["year"], date.today().year)
        self.assertEqual(response.data[-1]["month"], date.today().month)

    def test_history_default_months_parameter(self):
        response = self.client.get("/api/reports/history/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 6)  # documented default

    # --- past-month caching ---

    def test_past_month_summary_is_cached_not_recomputed(self):
        past_date = date.today() - relativedelta(months=2)
        Expense.objects.create(
            user=self.user, category=self.groceries, amount=Decimal("75.00"),
            merchant="Old Tesco run", date_incurred=past_date,
        )

        # Spy on _compute_and_cache without changing its behavior - lets
        # the real aggregation run normally, but records how many times
        # it's actually invoked across the two requests below.
        original_compute = MonthlyReportViewSet._compute_and_cache
        call_count = {"count": 0}

        def spy(self, user, year, month):
            call_count["count"] += 1
            return original_compute(self, user, year, month)

        with patch.object(MonthlyReportViewSet, "_compute_and_cache", new=spy):
            first_response = self.client.get(
                f"/api/reports/summary/?year={past_date.year}&month={past_date.month}"
            )
            second_response = self.client.get(
                f"/api/reports/summary/?year={past_date.year}&month={past_date.month}"
            )

        self.assertEqual(first_response.status_code, status.HTTP_200_OK)
        self.assertEqual(second_response.status_code, status.HTTP_200_OK)

        # Both requests should return identical, correct data...
        self.assertEqual(
            Decimal(str(first_response.data["total_spent"])), Decimal("75.00")
        )
        self.assertEqual(
            first_response.data["total_spent"], second_response.data["total_spent"]
        )

        # ...but the underlying aggregation should only have run ONCE -
        # the second request should have been served from the cached
        # MonthlyReport row, not recomputed from raw Expense rows.
        self.assertEqual(call_count["count"], 1)

    def test_current_month_summary_is_never_cached(self):
        # The opposite behavior, worth proving explicitly: the current
        # month is still "open" and must recompute every time, since new
        # expenses could be added between requests.
        today = date.today()
        Expense.objects.create(
            user=self.user, category=self.groceries, amount=Decimal("10.00"),
            merchant="First", date_incurred=today,
        )

        original_compute = MonthlyReportViewSet._compute_and_cache
        call_count = {"count": 0}

        def spy(self, user, year, month):
            call_count["count"] += 1
            return original_compute(self, user, year, month)

        with patch.object(MonthlyReportViewSet, "_compute_and_cache", new=spy):
            self.client.get(f"/api/reports/summary/?year={today.year}&month={today.month}")
            self.client.get(f"/api/reports/summary/?year={today.year}&month={today.month}")

        self.assertEqual(call_count["count"], 2)