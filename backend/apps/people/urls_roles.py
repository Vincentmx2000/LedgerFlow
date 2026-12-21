from django.urls import re_path
from .views import RoleDetailListView, RoleDetailView, RoleListCreateView

urlpatterns = [
    re_path(r"^/?$", RoleListCreateView.as_view(), name="roles-list-create"),
    re_path(r"^/details/?$", RoleDetailListView.as_view(), name="roles-details"),
    re_path(r"^/(?P<pk>[^/]+)/?$", RoleDetailView.as_view(), name="roles-detail"),
]

