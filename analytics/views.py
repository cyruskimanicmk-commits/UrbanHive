from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from marketing_site.throttling import AnalyticsRateThrottle, AnonAnalyticsRateThrottle, DashboardRateThrottle
from django.db.models import Sum, Avg, Max, Min, Count, Q
from django.utils import timezone
from datetime import datetime, timedelta, date
from decimal import Decimal
import os
import time
from django.conf import settings
from .serializers import (
    FacebookCAPIEventSerializer,
    GA4EventSerializer,
    GA4BatchEventSerializer,
    DailyKPISerializer,
    DashboardMetricsSerializer,
)
from .models import DailyKPI
from .facebook_capi import prepare_user_data, send_event_to_facebook
from .ga4_measurement import send_event_to_ga4, send_batch_events_to_ga4


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AnonAnalyticsRateThrottle])
def facebook_capi_endpoint(request):
    """
    Facebook Conversions API endpoint.
    
    Receives event data, hashes PII using SHA256, and forwards to Facebook.
    
    Expected JSON payload:
    {
        "event_name": "Purchase",
        "event_time": 1234567890,
        "event_source_url": "https://example.com/checkout",
        "action_source": "website",
        "user_data": {
            "email": "user@example.com",
            "phone": "+1234567890",
            "first_name": "John",
            "last_name": "Doe",
            "client_ip_address": "192.168.1.1",
            "client_user_agent": "Mozilla/5.0..."
        },
        "custom_data": {
            "currency": "USD",
            "value": 99.99,
            "order_id": "ORD-123"
        },
        "test_event_code": "TEST12345"  # Optional
    }
    """
    # Get Facebook configuration from environment
    pixel_id = os.getenv("FACEBOOK_PIXEL_ID", "")
    access_token = os.getenv("FACEBOOK_ACCESS_TOKEN", "")
    
    if not pixel_id or not access_token:
        return Response(
            {
                "error": "Facebook CAPI not configured. Missing FACEBOOK_PIXEL_ID or FACEBOOK_ACCESS_TOKEN.",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    
    # Validate request data
    serializer = FacebookCAPIEventSerializer(data=request.data)
    
    if not serializer.is_valid():
        return Response(
            {
                "error": "Invalid request data",
                "details": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    
    validated_data = serializer.validated_data
    
    # Prepare user data with hashed PII
    user_data_raw = validated_data.get("user_data", {})
    
    # Add IP address and user agent from request if not provided
    if "client_ip_address" not in user_data_raw:
        # Try to get IP from request
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            user_data_raw["client_ip_address"] = x_forwarded_for.split(",")[0].strip()
        else:
            user_data_raw["client_ip_address"] = request.META.get("REMOTE_ADDR", "")
    
    if "client_user_agent" not in user_data_raw:
        user_data_raw["client_user_agent"] = request.META.get("HTTP_USER_AGENT", "")
    
    # Prepare user data (hash PII)
    user_data = prepare_user_data(user_data_raw)
    
    # Get event time (use provided or current time)
    event_time = validated_data.get("event_time", int(time.time()))
    
    # Prepare custom data
    custom_data = validated_data.get("custom_data")
    if custom_data:
        # Convert Decimal to float for JSON serialization
        if "value" in custom_data and custom_data["value"] is not None:
            custom_data["value"] = float(custom_data["value"])
    
    # Send event to Facebook
    result = send_event_to_facebook(
        pixel_id=pixel_id,
        access_token=access_token,
        event_name=validated_data["event_name"],
        event_time=event_time,
        user_data=user_data,
        custom_data=custom_data,
        event_source_url=validated_data.get("event_source_url"),
        action_source=validated_data.get("action_source", "website"),
        test_event_code=validated_data.get("test_event_code"),
    )
    
    if result["success"]:
        return Response(
            {
                "success": True,
                "message": "Event sent to Facebook successfully",
                "facebook_response": result.get("response", {}),
            },
            status=status.HTTP_200_OK,
        )
    else:
        # Log error but return success to client (Facebook may have issues)
        # In production, you might want to log this to a monitoring service
        return Response(
            {
                "success": False,
                "error": "Failed to send event to Facebook",
                "details": result.get("error", "Unknown error"),
                "status_code": result.get("status_code"),
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )


@api_view(["POST"])
@permission_classes([AllowAny])
@throttle_classes([AnonAnalyticsRateThrottle])
def ga4_measurement_endpoint(request):
    """
    Google Analytics 4 Measurement Protocol endpoint.
    
    Receives events from the website, validates payloads, and forwards to GA4.
    
    POST /api/ga4/measurement/
    {
        "client_id": "1234567890.1234567890",
        "event_name": "purchase",
        "event_params": {
            "value": "99.99",
            "currency": "USD",
            "transaction_id": "T12345"
        },
        "user_id": "user_123",  // optional
        "user_properties": {     // optional
            "user_type": "premium"
        },
        "timestamp_micros": 1234567890000000,  // optional
        "debug_mode": false  // optional
    }
    """
    # Get GA4 configuration from environment
    measurement_id = os.getenv("GA4_MEASUREMENT_ID", "")
    api_secret = os.getenv("GA4_API_SECRET", "")
    
    if not measurement_id or not api_secret:
        return Response(
            {
                "error": "GA4 not configured. Missing GA4_MEASUREMENT_ID or GA4_API_SECRET.",
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
    
    # Check if this is a batch request
    if "events" in request.data and isinstance(request.data.get("events"), list):
        # Batch event request
        serializer = GA4BatchEventSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {
                    "error": "Invalid request data",
                    "details": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        validated_data = serializer.validated_data
        
        # Send batch events to GA4
        result = send_batch_events_to_ga4(
            measurement_id=measurement_id,
            api_secret=api_secret,
            client_id=validated_data["client_id"],
            events=validated_data["events"],
            user_id=validated_data.get("user_id"),
            user_properties=validated_data.get("user_properties"),
            debug_mode=validated_data.get("debug_mode", False),
        )
    else:
        # Single event request
        serializer = GA4EventSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {
                    "error": "Invalid request data",
                    "details": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        validated_data = serializer.validated_data
        
        # Send event to GA4
        result = send_event_to_ga4(
            measurement_id=measurement_id,
            api_secret=api_secret,
            client_id=validated_data["client_id"],
            event_name=validated_data["event_name"],
            event_params=validated_data.get("event_params"),
            user_id=validated_data.get("user_id"),
            user_properties=validated_data.get("user_properties"),
            timestamp_micros=validated_data.get("timestamp_micros"),
            debug_mode=validated_data.get("debug_mode", False),
        )
    
    if result["success"]:
        return Response(
            {
                "success": True,
                "message": result.get("message", "Event sent to GA4 successfully"),
                "ga4_response": result.get("response", {}),
            },
            status=status.HTTP_200_OK,
        )
    else:
        return Response(
            {
                "success": False,
                "error": "Failed to send event to GA4",
                "details": result.get("error", "Unknown error"),
                "status_code": result.get("status_code"),
            },
            status=status.HTTP_502_BAD_GATEWAY,
        )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
@throttle_classes([DashboardRateThrottle])
@cache_page(timeout=settings.CACHE_DASHBOARD_TIMEOUT, key_prefix="dashboard_metrics", cache="default")
def dashboard_metrics_endpoint(request):
    """
    Dashboard metrics endpoint.
    
    Returns aggregated daily KPI metrics for frontend dashboards.
    
    Query Parameters:
    - start_date (optional): Start date in YYYY-MM-DD format (default: 30 days ago)
    - end_date (optional): End date in YYYY-MM-DD format (default: today)
    - days (optional): Number of days to retrieve (default: 30, max: 365)
    
    GET /api/dashboard/metrics/
    GET /api/dashboard/metrics/?start_date=2025-01-01&end_date=2025-01-31
    GET /api/dashboard/metrics/?days=7
    """
    try:
        # Parse query parameters
        days_param = request.query_params.get("days", "30")
        start_date_param = request.query_params.get("start_date")
        end_date_param = request.query_params.get("end_date")
        
        # Determine date range
        today = timezone.now().date()
        end_date = today
        
        if end_date_param:
            try:
                end_date = datetime.strptime(end_date_param, "%Y-%m-%d").date()
                if end_date > today:
                    end_date = today
            except ValueError:
                return Response(
                    {"error": "Invalid end_date format. Use YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        
        if start_date_param:
            try:
                start_date = datetime.strptime(start_date_param, "%Y-%m-%d").date()
            except ValueError:
                return Response(
                    {"error": "Invalid start_date format. Use YYYY-MM-DD."},
                    status=status.HTTP_400_BAD_REQUEST,
                )
        else:
            # Use days parameter
            try:
                days = int(days_param)
                if days < 1:
                    days = 1
                elif days > 365:
                    days = 365
            except ValueError:
                days = 30
            
            start_date = end_date - timedelta(days=days - 1)
        
        # Ensure start_date is not after end_date
        if start_date > end_date:
            return Response(
                {"error": "start_date must be before or equal to end_date."},
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        # Query DailyKPI records for the date range
        kpi_records = DailyKPI.objects.filter(
            date__gte=start_date,
            date__lte=end_date,
        ).order_by("date")
        
        # Serialize daily metrics
        daily_metrics_serializer = DailyKPISerializer(kpi_records, many=True)
        daily_metrics = daily_metrics_serializer.data
        
        # Calculate summary statistics for the period
        if kpi_records.exists():
            # Aggregate totals
            period_summary = {
                "total_leads": kpi_records.aggregate(
                    total=Max("total_leads")
                )["total"] or 0,
                "new_leads_sum": kpi_records.aggregate(
                    total=Sum("new_leads")
                )["total"] or 0,
                "conversions_sum": kpi_records.aggregate(
                    total=Sum("conversions")
                )["total"] or 0,
                "total_consents_sum": kpi_records.aggregate(
                    total=Max("total_consents")
                )["total"] or 0,
                "granted_consents_sum": kpi_records.aggregate(
                    total=Max("granted_consents")
                )["total"] or 0,
                "avg_conversion_rate": float(
                    kpi_records.aggregate(avg=Avg("conversion_rate"))["avg"] or Decimal("0.00")
                ),
                "avg_consent_rate": float(
                    kpi_records.aggregate(avg=Avg("consent_rate"))["avg"] or Decimal("0.00")
                ),
                "max_active_users": kpi_records.aggregate(
                    max=Max("active_users")
                )["max"] or 0,
            }
            
            # Calculate overall conversion rate for the period
            if period_summary["total_leads"] > 0:
                period_summary["overall_conversion_rate"] = float(
                    (period_summary["conversions_sum"] / period_summary["total_leads"]) * 100
                )
            else:
                period_summary["overall_conversion_rate"] = 0.0
            
            # Calculate overall consent rate for the period
            if period_summary["total_consents_sum"] > 0:
                period_summary["overall_consent_rate"] = float(
                    (period_summary["granted_consents_sum"] / period_summary["total_consents_sum"]) * 100
                )
            else:
                period_summary["overall_consent_rate"] = 0.0
        else:
            # No KPI data for the period
            period_summary = {
                "total_leads": 0,
                "new_leads_sum": 0,
                "conversions_sum": 0,
                "total_consents_sum": 0,
                "granted_consents_sum": 0,
                "avg_conversion_rate": 0.0,
                "avg_consent_rate": 0.0,
                "overall_conversion_rate": 0.0,
                "overall_consent_rate": 0.0,
                "max_active_users": 0,
            }
        
        # Get latest KPI for current summary
        latest_kpi = DailyKPI.objects.order_by("-date").first()
        
        if latest_kpi:
            today_kpi = DailyKPI.objects.filter(date=today).first()
            summary = {
                "total_leads": latest_kpi.total_leads,
                "new_leads_today": today_kpi.new_leads if today_kpi else 0,
                "conversions": latest_kpi.conversions,
                "conversion_rate": float(latest_kpi.conversion_rate),
                "total_consents": latest_kpi.total_consents,
                "granted_consents": latest_kpi.granted_consents,
                "consent_rate": float(latest_kpi.consent_rate),
                "active_users": latest_kpi.active_users,
                "last_updated": latest_kpi.updated_at.isoformat(),
            }
        else:
            summary = {
                "total_leads": 0,
                "new_leads_today": 0,
                "conversions": 0,
                "conversion_rate": 0.0,
                "total_consents": 0,
                "granted_consents": 0,
                "consent_rate": 0.0,
                "active_users": 0,
                "last_updated": None,
            }
        
        # Build response
        response_data = {
            "date_range": {
                "start_date": start_date.isoformat(),
                "end_date": end_date.isoformat(),
                "days": (end_date - start_date).days + 1,
            },
            "summary": summary,
            "daily_metrics": daily_metrics,
            "period_summary": period_summary,
            "record_count": len(daily_metrics),
        }
        
        return Response(response_data, status=status.HTTP_200_OK)
    
    except Exception as e:
        return Response(
            {
                "error": "An error occurred while fetching dashboard metrics",
                "details": str(e),
            },
            status=status.HTTP_500_INTERNAL_SERVER_ERROR,
        )
