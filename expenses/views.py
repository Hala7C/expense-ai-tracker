from decimal import Decimal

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
        # Replace any existing receipt for this expense rather than erroring
        # out on the OneToOne constraint - re-uploading is a normal action
        # (e.g. user picked the wrong file the first time).
        Receipt.objects.filter(expense=expense).delete()
        serializer.save()


class MonthlyReportViewSet(viewsets.ReadOnlyModelViewSet):
    serializer_class = MonthlyReportSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        return MonthlyReport.objects.filter(user=self.request.user)

    @action(detail=False, methods=["get"], url_path="current")
    def current_month(self, request):
        """Compute an on-the-fly summary for the current month (not cached)."""
        from datetime import date
        today = date.today()
        expenses = Expense.objects.filter(
            user=request.user, date_incurred__year=today.year, date_incurred__month=today.month,
        )
        total = expenses.aggregate(total=Sum("amount"))["total"] or Decimal("0")
        breakdown = (
            expenses.values("category__name")
            .annotate(total=Sum("amount"))
            .order_by("-total")
        )
        return Response({
            "year": today.year,
            "month": today.month,
            "total_spent": total,
            "breakdown_by_category": list(breakdown),
        }, status=status.HTTP_200_OK)
