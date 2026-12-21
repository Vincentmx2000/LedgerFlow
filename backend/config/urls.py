"""Root URL configuration for LedgerFlow API.
Supports both with and without trailing slashes for full backward compatibility.
"""
from django.contrib import admin
from django.http import JsonResponse
from django.urls import include, path, re_path

from config.health import HealthCheckView


def api_not_found(request, exception=None):
    return JsonResponse(
        {
            "success": False,
            "message": f"Route not found - {request.path}",
        },
        status=404,
    )


urlpatterns = [
    path("admin/", admin.site.urls),
    # Health checks (exact parity with Express server.js)
    re_path(r"^$", HealthCheckView.as_view(), name="root-health"),
    re_path(r"^health/?$", HealthCheckView.as_view(), name="health"),
    re_path(r"^api/health/?$", HealthCheckView.as_view(), name="api-health"),
    # Feature API routes (no trailing slash prefix so sub-routes match both /foo and /foo/)
    path("api/auth", include("apps.accounts.urls")),
    path("api/people", include("apps.people.urls_people")),
    path("api/roles", include("apps.people.urls_roles")),
    path("api/transactions", include("apps.transactions.urls")),
    path("api/vaults", include("apps.vaults.urls")),
    path("api/split-collections", include("apps.split_collections.urls")),
    path("api/plans", include("apps.planner.urls")),
    path("api/dashboard", include("apps.dashboard.urls")),
]

handler404 = api_not_found

