from django.contrib import admin
from .models import Category, Expense, Receipt, MonthlyReport

admin.site.register(Category)
admin.site.register(Receipt)
admin.site.register(MonthlyReport)


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ["id", "user", "merchant", "amount", "currency", "category", "status", "is_anomaly"]
    list_filter = ["status", "is_anomaly", "category"]
    search_fields = ["merchant", "description"]
