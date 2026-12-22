"""Authentication views: register, login, refresh, logout, me, profile."""
from django.contrib.auth import authenticate
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.exceptions import TokenError
from rest_framework_simplejwt.tokens import RefreshToken

from .models import User
from .serializers import (
    LoginSerializer,
    RegisterSerializer,
    UpdateProfileSerializer,
    UserSerializer,
)


def _issue_tokens(user):
    refresh = RefreshToken.for_user(user)
    access = str(refresh.access_token)
    return {
        "token": access,  # Primary access token alias consumed by React AuthContext
        "access": access,
        "refresh": str(refresh),
    }


class RegisterView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if not serializer.is_valid():
            msg = next(iter(serializer.errors.values()))[0]
            return Response(
                {"success": False, "message": str(msg), "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = serializer.save()
        tokens = _issue_tokens(user)
        return Response(
            {
                "success": True,
                "message": "Account registered successfully",
                **tokens,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_201_CREATED,
        )


class LoginView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(
                {"success": False, "message": "Please provide both email and password"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        email = serializer.validated_data["email"]
        password = serializer.validated_data["password"]

        user = authenticate(request=request, email=email, password=password)
        if user is None:
            # Check inactive account separately only if needed; avoid leaking existence
            return Response(
                {"success": False, "message": "Invalid credentials. Please check your email and password."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        if not user.is_active:
            return Response(
                {"success": False, "message": "This account is deactivated."},
                status=status.HTTP_401_UNAUTHORIZED,
            )

        tokens = _issue_tokens(user)
        return Response(
            {
                "success": True,
                "message": "Logged in successfully",
                **tokens,
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )


class RefreshTokenView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def post(self, request):
        refresh_token_str = request.data.get("refresh")
        if not refresh_token_str:
            return Response(
                {"success": False, "message": "Refresh token is required"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            old_refresh = RefreshToken(refresh_token_str)
            user_id = old_refresh.get("id")
            user = User.objects.filter(id=user_id, is_active=True).first()
            if not user:
                return Response(
                    {"success": False, "message": "User belonging to this token no longer exists."},
                    status=status.HTTP_401_UNAUTHORIZED,
                )

            # Rotate and blacklist old refresh token
            try:
                old_refresh.blacklist()
            except Exception:
                pass

            tokens = _issue_tokens(user)
            return Response(
                {
                    "success": True,
                    **tokens,
                },
                status=status.HTTP_200_OK,
            )
        except TokenError:
            return Response(
                {"success": False, "message": "Not authorized, refresh token is invalid or expired"},
                status=status.HTTP_401_UNAUTHORIZED,
            )


class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request):
        refresh_token_str = request.data.get("refresh")
        if refresh_token_str:
            try:
                token = RefreshToken(refresh_token_str)
                token.blacklist()
            except TokenError:
                pass

        return Response(
            {"success": True, "message": "Logged out successfully"},
            status=status.HTTP_200_OK,
        )


class MeView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request):
        return Response(
            {
                "success": True,
                "user": UserSerializer(request.user).data,
            },
            status=status.HTTP_200_OK,
        )


class UpdateProfileView(APIView):
    permission_classes = [IsAuthenticated]

    def _handle_update(self, request):
        serializer = UpdateProfileSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            msg = next(iter(serializer.errors.values()))[0]
            return Response(
                {"success": False, "message": str(msg), "errors": serializer.errors},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        update_fields = ["updated_at"]
        if "name" in serializer.validated_data:
            user.name = serializer.validated_data["name"]
            update_fields.append("name")
        if "currency" in serializer.validated_data:
            user.currency = serializer.validated_data["currency"]
            update_fields.append("currency")

        user.save(update_fields=update_fields)
        return Response(
            {
                "success": True,
                "message": "Profile updated successfully",
                "user": UserSerializer(user).data,
            },
            status=status.HTTP_200_OK,
        )

    def put(self, request):
        return self._handle_update(request)

    def patch(self, request):
        return self._handle_update(request)

