from django.urls import re_path
from .views import PersonDetailView, PersonListCreateView, PersonTransactionsView

urlpatterns = [
    re_path(r"^/?$", PersonListCreateView.as_view(), name="people-list-create"),
    re_path(
        r"^/(?P<pk>[^/]+)/transactions/?$",
        PersonTransactionsView.as_view(),
        name="people-transactions",
    ),
    re_path(r"^/(?P<pk>[^/]+)/?$", PersonDetailView.as_view(), name="people-detail"),
]

