from django.urls import re_path
from .views import (
    VaultAddCashView,
    VaultClaimView,
    VaultContributionsView,
    VaultDetailView,
    VaultListCreateView,
)

urlpatterns = [
    re_path(r"^/?$", VaultListCreateView.as_view(), name="vaults-list-create"),
    re_path(r"^/(?P<pk>[^/]+)/add-cash/?$", VaultAddCashView.as_view(), name="vaults-add-cash"),
    re_path(r"^/(?P<pk>[^/]+)/claim/?$", VaultClaimView.as_view(), name="vaults-claim"),
    re_path(
        r"^/(?P<pk>[^/]+)/contributions/?$",
        VaultContributionsView.as_view(),
        name="vaults-contributions",
    ),
    re_path(r"^/(?P<pk>[^/]+)/?$", VaultDetailView.as_view(), name="vaults-detail"),
]

