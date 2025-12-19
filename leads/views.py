"""
API views for Lead endpoints.
"""
from rest_framework import status
from rest_framework.decorators import api_view, permission_classes, throttle_classes
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from django.views.decorators.cache import cache_page
from django.conf import settings
from .models import Lead
from .serializers import LeadSerializer, LeadCreateSerializer
from marketing_site.throttling import ConsentRateThrottle
from analytics.event_bus import track_event


@api_view(["GET", "POST"])
@permission_classes([IsAuthenticated])
@throttle_classes([ConsentRateThrottle])
def lead_list_create_view(request):
    """
    List all leads or create a new lead.
    
    GET /api/leads/ - List all leads (cached)
    POST /api/leads/ - Create a new lead
    """
    if request.method == "GET":
        # Apply cache only for GET requests
        from django.views.decorators.cache import cache_page
        from functools import wraps
        
        @cache_page(timeout=settings.CACHE_LEAD_LIST_TIMEOUT, key_prefix="lead_list", cache="default")
        def _get_leads(request):
            # List all leads (excluding soft-deleted)
            leads = Lead.objects.all()
            
            # Optional filtering
            status_filter = request.query_params.get("status")
            lead_source_filter = request.query_params.get("lead_source")
            consent_status_filter = request.query_params.get("consent_status")
            
            if status_filter:
                leads = leads.filter(status=status_filter)
            if lead_source_filter:
                leads = leads.filter(lead_source=lead_source_filter)
            if consent_status_filter:
                leads = leads.filter(consent_status=consent_status_filter)
            
            serializer = LeadSerializer(leads, many=True)
            return Response(serializer.data, status=status.HTTP_200_OK)
        
        return _get_leads(request)
    
    elif request.method == "POST":
        # Create a new lead
        serializer = LeadCreateSerializer(data=request.data)
        
        if serializer.is_valid():
            lead = serializer.save()
            
            # Invalidate lead list cache after creating a new lead
            from marketing_site.cache_utils import invalidate_lead_list_cache
            invalidate_lead_list_cache()
            
            # Analytics & attribution
            try:
                form_id = request.data.get("form_id")
                client_user_id = request.data.get("client_user_id")
                session_id = request.data.get("session_id")
                device = request.META.get("HTTP_USER_AGENT", "")
                parcel_id = request.data.get("parcel_id") or request.data.get("parcel")
                track_event(
                    "lead_submitted",
                    session_id=session_id,
                    user_id=getattr(request.user, "id", None),
                    client_user_id=client_user_id,
                    event_properties={
                        "parcel_id": parcel_id,
                        "source": serializer.validated_data.get("lead_source"),
                        "device": device,
                        "form_id": form_id,
                    },
                    pii={"email": lead.email, "phone": lead.phone},
                )
            except Exception:
                pass

            response_serializer = LeadSerializer(lead)
            return Response(
                {
                    "message": "Lead created successfully",
                    "lead": response_serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        
        return Response(
            {
                "error": "Invalid request data",
                "details": serializer.errors,
            },
            status=status.HTTP_400_BAD_REQUEST,
        )


@api_view(["GET", "PUT", "PATCH", "DELETE"])
@permission_classes([IsAuthenticated])
@throttle_classes([ConsentRateThrottle])
def lead_detail_view(request, pk):
    """
    Retrieve, update, or delete a lead.
    
    GET /api/leads/{id}/ - Get lead details
    PUT /api/leads/{id}/ - Update lead (full)
    PATCH /api/leads/{id}/ - Update lead (partial)
    DELETE /api/leads/{id}/ - Soft delete lead
    """
    try:
        lead = Lead.objects.get(pk=pk)
    except Lead.DoesNotExist:
        return Response(
            {"error": "Lead not found"},
            status=status.HTTP_404_NOT_FOUND,
        )
    
    if request.method == "GET":
        serializer = LeadSerializer(lead)
        return Response(serializer.data, status=status.HTTP_200_OK)
    
    elif request.method == "PUT":
        serializer = LeadCreateSerializer(lead, data=request.data)
        if serializer.is_valid():
            serializer.save()
            
            # Invalidate lead list cache after updating a lead
            from marketing_site.cache_utils import invalidate_lead_list_cache
            invalidate_lead_list_cache()
            
            response_serializer = LeadSerializer(lead)
            return Response(
                {
                    "message": "Lead updated successfully",
                    "lead": response_serializer.data,
                },
                status=status.HTTP_200_OK,
            )
        return Response(
            {"error": "Invalid request data", "details": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )
    
    elif request.method == "PATCH":
        serializer = LeadCreateSerializer(lead, data=request.data, partial=True)
        if serializer.is_valid():
            serializer.save()
            
            # Invalidate lead list cache after updating a lead
            from marketing_site.cache_utils import invalidate_lead_list_cache
            invalidate_lead_list_cache()
            
            response_serializer = LeadSerializer(lead)
            return Response(
                {
                    "message": "Lead updated successfully",
                    "lead": response_serializer.data,
                },
                status=status.HTTP_200_OK,
            )
        return Response(
            {"error": "Invalid request data", "details": serializer.errors},
            status=status.HTTP_400_BAD_REQUEST,
        )
    
    elif request.method == "DELETE":
        lead.soft_delete()
        
        # Invalidate lead list cache after deleting a lead
        from marketing_site.cache_utils import invalidate_lead_list_cache
        invalidate_lead_list_cache()
        
        return Response(
            {"message": "Lead deleted successfully"},
            status=status.HTTP_200_OK,
        )
