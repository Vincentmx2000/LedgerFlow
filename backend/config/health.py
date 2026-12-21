"""Health check view matching the existing LedgerFlow API contract."""
from django.db import connection
from django.utils import timezone
from rest_framework import status
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView


class HealthCheckView(APIView):
    permission_classes = [AllowAny]
    authentication_classes = []

    def get(self, request):
        db_status = "disconnected"
        db_engine = connection.vendor
        http_status = status.HTTP_200_OK
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
                cursor.fetchone()
            db_status = "connected"
        except Exception:
            db_status = "disconnected"
            http_status = status.HTTP_503_SERVICE_UNAVAILABLE

        return Response(
            {
                "status": "ok" if db_status == "connected" else "degraded",
                "name": "LedgerFlow API",
                "version": "2.0.0",
                "backend": "django",
                "database_engine": db_engine,
                "timestamp": timezone.now().isoformat(),
                "database": db_status,
            },
            status=http_status,
        )

