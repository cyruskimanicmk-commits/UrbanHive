"""
Health check views.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from django.db import connection


class HealthCheckView(APIView):
    """Liveness probe."""
    permission_classes = []
    
    def get(self, request):
        return Response({"status": "healthy"})


class ReadinessCheckView(APIView):
    """Readiness probe."""
    permission_classes = []
    
    def get(self, request):
        # Check database connection
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT 1")
        except Exception:
            return Response(
                {"status": "not_ready", "error": "Database connection failed"},
                status=status.HTTP_503_SERVICE_UNAVAILABLE
            )
        
        return Response({"status": "ready"})





