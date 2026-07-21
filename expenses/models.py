from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone
from django.core.validators import FileExtensionValidator

def validate_not_future_date(value):
    if value > timezone.localdate():
        raise ValidationError("Expense date cannot be in the future.")


class Category(models.Model):
    """Expense category. Seeded with defaults, extendable per user."""
    name = models.CharField(max_length=100, unique=True)
    is_default = models.BooleanField(default=False)

    class Meta:
        verbose_name_plural = "categories"
        ordering = ["name"]

    def __str__(self):
        return self.name


class Expense(models.Model):
    """A single expense record, optionally linked to an uploaded receipt."""

    class Status(models.TextChoices):
        PENDING_REVIEW = "pending_review", "Pending Review"
        CONFIRMED = "confirmed", "Confirmed"

    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="expenses")
    category = models.ForeignKey(Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="expenses")
    amount = models.DecimalField(max_digits=10, decimal_places=2)
    currency = models.CharField(max_length=3, default="GBP")
    merchant = models.CharField(max_length=255, blank=True)
    description = models.CharField(max_length=500, blank=True)
    date_incurred = models.DateField(validators=[validate_not_future_date])
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.PENDING_REVIEW)

    # AI categorization metadata
    ai_suggested_category = models.ForeignKey(
        Category, on_delete=models.SET_NULL, null=True, blank=True, related_name="ai_suggested_for"
    )
    ai_confidence = models.FloatField(null=True, blank=True)
    is_anomaly = models.BooleanField(default=False)
    anomaly_reason = models.CharField(max_length=255, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-date_incurred"]
        indexes = [
            models.Index(fields=["user", "date_incurred"]),
            models.Index(fields=["user", "category"]),
        ]

    def __str__(self):
        return f"{self.merchant or 'Expense'} - {self.amount} {self.currency}"


class Receipt(models.Model):
    """An uploaded receipt file linked to an expense, used as AI input."""
    expense = models.OneToOneField(Expense, on_delete=models.CASCADE, related_name="receipt")
    file = models.FileField(upload_to="receipts/%Y/%m/",validators=[
            FileExtensionValidator(
                allowed_extensions=["pdf", "doc", "docx", "jpg", "png"]
            )
        ])
    raw_extracted_text = models.TextField(blank=True)
    uploaded_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"Receipt for expense #{self.expense_id}"


class MonthlyReport(models.Model):
    """Cached monthly summary so the dashboard doesn't recompute on every request."""
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="reports")
    year = models.IntegerField()
    month = models.IntegerField()
    total_spent = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    breakdown_by_category = models.JSONField(default=dict)
    generated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ["user", "year", "month"]

    def __str__(self):
        return f"Report {self.user_id} {self.year}-{self.month:02d}"
