from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated, AllowAny
from rest_framework.response import Response
from django.views.decorators.cache import cache_page
from django.views.decorators.vary import vary_on_headers
from django.conf import settings
from marketing_site.throttling import ConsentRateThrottle, AnonConsentRateThrottle
from django.utils import timezone
from .models import Consent
from .serializers import (
    ConsentRecordSerializer,
    ConsentStatusSerializer,
    ConsentSummarySerializer,
    UserConsentStatusSerializer,
)
from celery import shared_task
from sendgrid import SendGridAPIClient
from sendgrid.helpers.mail import Mail


def get_client_ip(request):
    """Extract client IP address from request."""
    x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
    if x_forwarded_for:
        ip = x_forwarded_for.split(",")[0].strip()
    else:
        ip = request.META.get("REMOTE_ADDR", "")
    return ip


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([ConsentRateThrottle])
def consent_endpoint(request):
    """
    Handle consent operations.
    
    POST /api/consent/ - Record a consent decision
    GET /api/consent/ - Get consent status for the authenticated user
    """
    if request.method == "POST":
        # Record consent decision
        serializer = ConsentRecordSerializer(data=request.data)
        
        if not serializer.is_valid():
            return Response(
                {
                    "error": "Invalid request data",
                    "details": serializer.errors,
                },
                status=status.HTTP_400_BAD_REQUEST,
            )
        
        validated_data = serializer.validated_data
        consent_type = validated_data["consent_type"]
        decision = validated_data["decision"]
        expires_in_days = validated_data.get("expires_in_days")
        metadata = validated_data.get("metadata", {})
        
        # Map decision to status
        status_value = "granted" if decision == "accept" else "revoked"
        
        # Calculate expiration date if provided
        expires_at = None
        if expires_in_days:
            expires_at = timezone.now() + timezone.timedelta(days=expires_in_days)
        
        # Get client IP and user agent
        ip_address = get_client_ip(request)
        user_agent = request.META.get("HTTP_USER_AGENT", "")
        
        # Create consent record
        consent = Consent.objects.create(
            user=request.user,
            consent_type=consent_type,
            status=status_value,
            ip_address=ip_address,
            user_agent=user_agent,
            expires_at=expires_at,
            metadata=metadata,
        )
        
        # Return the created consent
        response_serializer = ConsentStatusSerializer(consent)
        
        # Invalidate user consent cache after creating/updating consent
        from marketing_site.cache_utils import invalidate_user_consent_cache
        invalidate_user_consent_cache(user_id=request.user.id)
        
        return Response(
            {
                "message": f"Consent {decision}ed successfully",
                "consent": response_serializer.data,
            },
            status=status.HTTP_201_CREATED,
        )
    
    else:  # GET request
        # Apply cache for GET requests (per user)
        from functools import wraps
        from django.views.decorators.cache import cache_page
        from django.views.decorators.vary import vary_on_headers
        
        @vary_on_headers("Authorization")
        @cache_page(timeout=settings.CACHE_CONSENT_TIMEOUT, key_prefix=f"consent_user_{request.user.id}", cache="default")
        def _get_consent(request):
            # Get consent status
            user = request.user
            
            # Check if requesting summary
            summary_requested = request.query_params.get("summary", "").lower() == "true"
            consent_type_filter = request.query_params.get("consent_type")
            
            if summary_requested:
                # Return summary of latest consent per type
                consent_types = [choice[0] for choice in Consent.CONSENT_TYPE_CHOICES]
                summary_data = []
                
                for consent_type in consent_types:
                    if consent_type_filter and consent_type != consent_type_filter:
                        continue
                    
                    # Get latest consent for this type
                    latest_consent = Consent.get_latest_consent(user, consent_type)
                    
                    if latest_consent:
                        summary_data.append({
                            "consent_type": consent_type,
                            "consent_type_display": latest_consent.get_consent_type_display(),
                            "latest_status": latest_consent.status,
                            "latest_status_display": latest_consent.get_status_display(),
                            "is_active": latest_consent.is_active,
                            "timestamp": latest_consent.timestamp,
                            "expires_at": latest_consent.expires_at,
                        })
                    else:
                        # No consent record found
                        summary_data.append({
                            "consent_type": consent_type,
                            "consent_type_display": dict(Consent.CONSENT_TYPE_CHOICES).get(consent_type, consent_type),
                            "latest_status": "pending",
                            "latest_status_display": "Pending",
                            "is_active": False,
                            "timestamp": None,
                            "expires_at": None,
                        })
                
                serializer = ConsentSummarySerializer(summary_data, many=True)
                
                return Response(
                    {
                        "user_email": user.email,
                        "user_id": user.id,
                        "summary": serializer.data,
                    },
                    status=status.HTTP_200_OK,
                )
            else:
                # Return all consent records
                queryset = Consent.objects.filter(user=user)
                
                if consent_type_filter:
                    queryset = queryset.filter(consent_type=consent_type_filter)
                
                queryset = queryset.order_by("-timestamp")
                
                serializer = ConsentStatusSerializer(queryset, many=True)
                
                return Response(
                    {
                        "user_email": user.email,
                        "user_id": user.id,
                        "consents": serializer.data,
                        "count": queryset.count(),
                    },
                    status=status.HTTP_200_OK,
                )
        
        return _get_consent(request)


@api_view(["GET"])
@permission_classes([IsAuthenticated])
@throttle_classes([ConsentRateThrottle])
@vary_on_headers("Authorization")
@cache_page(timeout=settings.CACHE_CONSENT_TIMEOUT, key_prefix="consent_by_type", cache="default")
def get_consent_by_type(request, consent_type):
    """
    Get the latest consent status for a specific consent type.
    
    GET /api/consent/{consent_type}/
    Example: GET /api/consent/marketing/
    """
    # Validate consent type
    valid_types = [choice[0] for choice in Consent.CONSENT_TYPE_CHOICES]
    if consent_type not in valid_types:
        return Response(
            {
                "error": "Invalid consent type",
                "valid_types": valid_types,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    
    user = request.user
    latest_consent = Consent.get_latest_consent(user, consent_type)
    
    if not latest_consent:
        return Response(
            {
                "user_email": user.email,
                "user_id": user.id,
                "consent_type": consent_type,
                "consent_type_display": dict(Consent.CONSENT_TYPE_CHOICES).get(consent_type, consent_type),
                "message": "No consent record found for this type",
                "status": "pending",
                "is_active": False,
            },
            status=status.HTTP_200_OK,
        )
    
    serializer = ConsentStatusSerializer(latest_consent)
    
    return Response(
        {
            "user_email": user.email,
            "user_id": user.id,
            "consent": serializer.data,
        },
        status=status.HTTP_200_OK,
    )


@api_view(["GET"])
@permission_classes([IsAuthenticated])
@throttle_classes([ConsentRateThrottle])
@vary_on_headers("Authorization")
@cache_page(timeout=settings.CACHE_CONSENT_TIMEOUT, key_prefix="consent_active", cache="default")
def check_active_consent(request, consent_type):
    """
    Check if user has active consent for a specific type.
    
    GET /api/consent/{consent_type}/active/
    Returns boolean indicating if consent is active.
    """
    # Validate consent type
    valid_types = [choice[0] for choice in Consent.CONSENT_TYPE_CHOICES]
    if consent_type not in valid_types:
        return Response(
            {
                "error": "Invalid consent type",
                "valid_types": valid_types,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )
    
    user = request.user
    has_active = Consent.has_active_consent(user, consent_type)
    
    return Response(
        {
            "user_email": user.email,
            "user_id": user.id,
            "consent_type": consent_type,
            "consent_type_display": dict(Consent.CONSENT_TYPE_CHOICES).get(consent_type, consent_type),
            "has_active_consent": has_active,
        },
        status=status.HTTP_200_OK,
    )


def _send_privacy_email(subject: str, to_email: str, content: str):
    api_key = getattr(settings, "SENDGRID_API_KEY", None)
    if not api_key:
        return
    message = Mail(
        from_email=getattr(settings, "SENDGRID_FROM_EMAIL", "noreply@example.com"),
        to_emails=to_email,
        subject=subject,
        html_content=content,
    )
    try:
        sg = SendGridAPIClient(api_key)
        sg.send(message)
    except Exception:
        pass


@shared_task(name="privacy.request_access")
def privacy_request_access_task(user_email: str):
    _send_privacy_email("Data Access Request", user_email, "We have received your data access request.")


@shared_task(name="privacy.request_erasure")
def privacy_request_erasure_task(user_email: str):
    _send_privacy_email("Data Erasure Request", user_email, "We have received your data erasure request.")


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def request_data_access(request):
    email = request.user.email
    privacy_request_access_task.delay(email)
    return Response({"status": "received"}, status=status.HTTP_202_ACCEPTED)


@api_view(["POST"])
@permission_classes([IsAuthenticated])
def request_data_erasure(request):
    email = request.user.email
    privacy_request_erasure_task.delay(email)
    return Response({"status": "received"}, status=status.HTTP_202_ACCEPTED)
