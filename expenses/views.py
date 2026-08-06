from decimal import Decimal
from datetime import date
from dateutil.relativedelta import relativedelta
from django.db.models import Sum
from rest_framework import viewsets, status, permissions, generics
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Category, Expense, Receipt, MonthlyReport
from .serializers import (
    CategorySerializer, ExpenseSerializer, ReceiptSerializer, MonthlyReportSerializer,
    RegisterSerializer,
)
from .services.ai_categorizer import categorize_expense
from .services.receipt_ocr import extract_receipt_data

class RegisterView(generics.CreateAPIView):
    """Public sign-up endpoint. Anyone can hit this, no auth required."""
    serializer_class = RegisterSerializer
    permission_classes = [permissions.AllowAny]


class CategoryViewSet(viewsets.ModelViewSet):
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    permission_classes = [permissions.IsAuthenticated]


class ExpenseViewSet(viewsets.ModelViewSet):
    serializer_class = ExpenseSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        # Users only ever see their own expenses.
        qs = Expense.objects.filter(user=self.request.user).select_related("category", "ai_suggested_category")
        category_id = self.request.query_params.get("category")
        if category_id:
            qs = qs.filter(category_id=category_id)
        return qs

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)

    @action(detail=True, methods=["post"], url_path="categorize")
    def categorize(self, request, pk=None):
        """Trigger (or re-trigger) AI categorization for an existing expense."""
        expense = self.get_object()
        receipt_text = getattr(expense, "receipt", None)
        receipt_text = receipt_text.raw_extracted_text if receipt_text else ""

        result = categorize_expense(
            merchant=expense.merchant,
            amount=str(expense.amount),
            currency=expense.currency,
            description=expense.description,
            receipt_text=receipt_text,
            known_categories=list(Category.objects.values_list("name", flat=True)),
        )

        suggested_category, _ = Category.objects.get_or_create(name=result.category_name)
        expense.ai_suggested_category = suggested_category
        expense.ai_confidence = result.confidence
        expense.is_anomaly = result.is_anomaly
        expense.anomaly_reason = result.anomaly_reason
        expense.save()

        return Response(ExpenseSerializer(expense).data)


class ReceiptViewSet(viewsets.ModelViewSet):
    serializer_class = ReceiptSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return Receipt.objects.filter(expense__user=self.request.user)

    def perform_create(self, serializer):
        expense = serializer.validated_data["expense"]
        uploaded_file = serializer.validated_data["file"]

        # Replace any existing receipt for this expense rather than erroring
        # out on the OneToOne constraint.
        Receipt.objects.filter(expense=expense).delete()

        # Read the file bytes BEFORE saving - once saved to S3, we'd need
        # a separate download round-trip to read it back for Textract.
        # Cheaper to grab the bytes we already have in memory right now.
        file_bytes = uploaded_file.read()
        uploaded_file.seek(0)  # reset pointer so serializer.save() can still read it for the actual upload

        ocr_result = extract_receipt_data(file_bytes)

        receipt = serializer.save(raw_extracted_text=ocr_result.raw_text)

        # If the expense doesn't already have a merchant/amount set, use
        # what Textract found as a starting point - the user can still
        # correct it via the existing edit flow, this just saves typing.
        updated_fields = []
        if not expense.merchant and ocr_result.vendor_name:
            expense.merchant = ocr_result.vendor_name
            updated_fields.append("merchant")
        if updated_fields:
            expense.save(update_fields=updated_fields)

        self._ocr_result = ocr_result  # stash for the response, see below

    def create(self, request, *args, **kwargs):
        response = super().create(request, *args, **kwargs)
        # Surface the structured OCR fields in the response so the
        # frontend can show "we detected: Tesco, £24.50" without a
        # second API call.
        if hasattr(self, "_ocr_result"):
            response.data["ocr_detected"] = {
                "vendor_name": self._ocr_result.vendor_name,
                "total_amount": self._ocr_result.total_amount,
                "transaction_date": self._ocr_result.transaction_date,
            }
        return response


class MonthlyReportViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MonthlyReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MonthlyReport.objects.filter(user=self.request.user)

    def _compute_and_cache(self, user, year, month):
        """
        Compute a month's summary from raw Expense rows and upsert it into
        MonthlyReport. Called for the current month (always, since it's
        still changing) and for any past month not yet cached.
        """
        expenses = Expense.objects.filter(user=user, date_incurred__year=year, date_incurred__month=month)
        total = expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0")
 
        raw_breakdown = (
            expenses.values("category__name")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )
        # JSONField's default encoder can't serialize Decimal - convert to
        # float before it gets anywhere near json.dumps.
        breakdown = [
            {"category__name": row["category__name"], "total": float(row["total"] or 0)}
            for row in raw_breakdown
        ]
 
        report, _ = MonthlyReport.objects.update_or_create(
            user=user, year=year, month=month,
            defaults={"total_spent": total, "breakdown_by_category": breakdown},
        )
        return report

    def _get_summary(self, user, year, month):
        today = date.today()
        is_current_month = (year, month) == (today.year, today.month)

        if not is_current_month:
            # Past months are closed - their totals can't change, so serve
            # the cached row if we already computed it once.
            cached = MonthlyReport.objects.filter(user=user, year=year, month=month).first()
            if cached:
                return cached

        # Current month (always recompute - it's a moving target) or a
        # past month we haven't cached yet.
        return self._compute_and_cache(user, year, month)

    @action(detail=False, methods=["get"], url_path="summary")
    def summary(self, request):
        """GET /api/reports/summary/?year=2026&month=7  (defaults to current month)"""
        today = date.today()
        try:
            year = int(request.query_params.get("year", today.year))
            month = int(request.query_params.get("month", today.month))
            if not (1 <= month <= 12):
                raise ValueError
        except ValueError:
            return Response({"detail": "Invalid year or month."}, status=status.HTTP_400_BAD_REQUEST)

        report = self._get_summary(request.user, year, month)
        return Response(MonthlyReportSerializer(report).data)

    @action(detail=False, methods=["get"], url_path="history")
    def history(self, request):
        """GET /api/reports/history/?months=6  - last N months, oldest first."""
        try:
            months_back = int(request.query_params.get("months", 6))
            months_back = max(1, min(months_back, 24))  # sane bounds
        except ValueError:
            return Response({"detail": "Invalid months parameter."}, status=status.HTTP_400_BAD_REQUEST)

        today = date.today()
        results = []
        for i in range(months_back - 1, -1, -1):
            target = today.replace(day=1) - relativedelta(months=i)
            report = self._get_summary(request.user, target.year, target.month)
            results.append(MonthlyReportSerializer(report).data)

        return Response(results)
