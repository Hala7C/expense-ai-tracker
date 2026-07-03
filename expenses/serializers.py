from rest_framework import serializers
from .models import Category, Expense, Receipt, MonthlyReport


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "is_default"]


class ReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Receipt
        fields = ["id", "file", "raw_extracted_text", "uploaded_at"]
        read_only_fields = ["raw_extracted_text", "uploaded_at"]


class ExpenseSerializer(serializers.ModelSerializer):
    receipt = ReceiptSerializer(read_only=True)
    category_name = serializers.CharField(source="category.name", read_only=True)
    ai_suggested_category_name = serializers.CharField(source="ai_suggested_category.name", read_only=True)

    class Meta:
        model = Expense
        fields = [
            "id", "user", "category", "category_name", "amount", "currency",
            "merchant", "description", "date_incurred", "status",
            "ai_suggested_category", "ai_suggested_category_name", "ai_confidence",
            "is_anomaly", "anomaly_reason", "receipt", "created_at", "updated_at",
        ]
        read_only_fields = [
            "user", "ai_suggested_category", "ai_confidence",
            "is_anomaly", "anomaly_reason", "created_at", "updated_at",
        ]


class MonthlyReportSerializer(serializers.ModelSerializer):
    class Meta:
        model = MonthlyReport
        fields = ["id", "year", "month", "total_spent", "breakdown_by_category", "generated_at"]
