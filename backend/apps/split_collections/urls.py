from django.urls import re_path
from .views import (
    SplitCollectionDetailView,
    SplitCollectionListCreateView,
    SplitParticipantStatusView,
)

urlpatterns = [
    re_path(r"^/?$", SplitCollectionListCreateView.as_view(), name="splits-list-create"),
    re_path(
        r"^/(?P<pk>[^/]+)/participants/(?P<participant_id>[^/]+)/status/?$",
        SplitParticipantStatusView.as_view(),
        name="splits-participant-status",
    ),
    re_path(r"^/(?P<pk>[^/]+)/?$", SplitCollectionDetailView.as_view(), name="splits-detail"),
]

