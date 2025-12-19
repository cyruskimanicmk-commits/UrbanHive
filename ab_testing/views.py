"""
API views for A/B testing.
"""
from rest_framework.decorators import api_view, permission_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework import status
from ab_testing.utils import record_conversion, get_test_statistics
import logging

logger = logging.getLogger(__name__)


@api_view(["POST"])
@permission_classes([AllowAny])
def record_conversion_view(request):
    """
    API endpoint to record a conversion for an A/B test.
    
    Body:
    {
        "test_name": "homepage_cta"
    }
    """
    test_name = request.data.get("test_name")
    
    if not test_name:
        return Response(
            {"error": "test_name is required"},
            status=status.HTTP_400_BAD_REQUEST,
        )
    
    # Get user or session
    user = request.user if request.user.is_authenticated else None
    session_id = request.session.session_key if hasattr(request, "session") else None
    
    # Record conversion
    success = record_conversion(test_name, user=user, session_id=session_id)
    
    if success:
        return Response(
            {"success": True, "message": "Conversion recorded"},
            status=status.HTTP_200_OK,
        )
    else:
        return Response(
            {"success": False, "error": "Failed to record conversion"},
            status=status.HTTP_400_BAD_REQUEST,
        )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
def test_statistics_view(request, test_name):
    """
    API endpoint to get statistics for an A/B test.
    
    Requires authentication.
    """
    stats = get_test_statistics(test_name)
    
    if not stats:
        return Response(
            {"error": "Test not found or has no statistics"},
            status=status.HTTP_404_NOT_FOUND,
        )
    
    return Response(stats, status=status.HTTP_200_OK)

