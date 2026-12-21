from django.urls import re_path
from .views import TransactionDetailView, TransactionListCreateView

urlpatterns = [
    re_path(r"^/?$", TransactionListCreateView.as_view(), name="transactions-list-create"),
    re_path(r"^/(?P<pk>[^/]+)/?$", TransactionDetailView.as_view(), name="transactions-detail"),
]

