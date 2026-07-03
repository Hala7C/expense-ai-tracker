from rest_framework.routers import DefaultRouter
from .views import CategoryViewSet, ExpenseViewSet, ReceiptViewSet, MonthlyReportViewSet

router = DefaultRouter()
router.register("categories", CategoryViewSet, basename="category")
router.register("expenses", ExpenseViewSet, basename="expense")
router.register("receipts", ReceiptViewSet, basename="receipt")
router.register("reports", MonthlyReportViewSet, basename="report")

urlpatterns = router.urls
