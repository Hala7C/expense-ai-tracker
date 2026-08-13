from django.contrib.auth import get_user_model
from rest_framework import serializers
from .models import Category, Expense, Receipt, MonthlyReport

User = get_user_model()


class RegisterSerializer(serializers.ModelSerializer):
    password = serializers.CharField(write_only=True, min_length=8)

    class Meta:
        model = User
        fields = ["id", "username", "email", "password"]

    def create(self, validated_data):
        return User.objects.create_user(
            username=validated_data["username"],
            email=validated_data.get("email", ""),
            password=validated_data["password"],
        )


class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ["id", "name", "is_default"]


# --- Replace ReceiptSerializer in expenses/serializers.py with this ---

class ReceiptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Receipt
        fields = ["id", "expense", "file", "raw_extracted_text", "uploaded_at"]
        read_only_fields = ["raw_extracted_text", "uploaded_at"]
        extra_kwargs = {
            "expense": {"validators": []},
        }

    def validate_expense(self, expense):
        request = self.context["request"]
        if expense.user != request.user:
            raise serializers.ValidationError("You don't have permission to modify this expense.")
        return expense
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
