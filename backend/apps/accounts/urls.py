from django.urls import re_path
from .views import (
    LoginView,
    LogoutView,
    MeView,
    RefreshTokenView,
    RegisterView,
    UpdateProfileView,
)

urlpatterns = [
    re_path(r"^/register/?$", RegisterView.as_view(), name="auth-register"),
    re_path(r"^/login/?$", LoginView.as_view(), name="auth-login"),
    re_path(r"^/refresh/?$", RefreshTokenView.as_view(), name="auth-refresh"),
    re_path(r"^/token/refresh/?$", RefreshTokenView.as_view(), name="auth-token-refresh"),
    re_path(r"^/logout/?$", LogoutView.as_view(), name="auth-logout"),
    re_path(r"^/me/?$", MeView.as_view(), name="auth-me"),
    re_path(r"^/profile/?$", UpdateProfileView.as_view(), name="auth-profile"),
]

