from django.urls import re_path
from .views import PlanCompleteView, PlanDetailView, PlanListCreateView

urlpatterns = [
    re_path(r"^/?$", PlanListCreateView.as_view(), name="plans-list-create"),
    re_path(r"^/(?P<pk>[^/]+)/complete/?$", PlanCompleteView.as_view(), name="plans-complete"),
    re_path(r"^/(?P<pk>[^/]+)/?$", PlanDetailView.as_view(), name="plans-detail"),
]

