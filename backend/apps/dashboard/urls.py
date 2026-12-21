from django.urls import re_path
from .views import DashboardSummaryView

urlpatterns = [
    re_path(r"^/?$", DashboardSummaryView.as_view(), name="dashboard-summary"),
    re_path(r"^/summary/?$", DashboardSummaryView.as_view(), name="dashboard-summary-alias"),
]

