"""
Lead API views.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import AllowAny, IsAuthenticated
from django.utils import timezone
from core.services.lead_service import LeadService
from core.services.event_gateway_service import EventGatewayService
from core.services.event_service import EventService
from core.models.lead import Lead
from .serializers import LeadCreateSerializer, LeadSerializer
from integration_queue.tasks import sync_lead_to_zoho_task, create_zoho_project_tasks_task
from rest_framework.throttling import ScopedRateThrottle


class LeadIngestView(APIView):
    """
    Idempotent lead ingest with dedup_key and signature.
    Routes through EventGatewayService for consistent ingress controls.
    """

    permission_classes = [AllowAny]
    throttle_scope = "lead_intake"
    throttle_classes = [ScopedRateThrottle]

    def post(self, request):
        dedup_key = request.data.get("dedup_key") or request.data.get("idempotency_key")
        if not dedup_key:
            return Response({"error": "dedup_key is required"}, status=status.HTTP_400_BAD_REQUEST)

        service = EventGatewayService()
        try:
            service.ingest_event(
                name="LeadSubmit",
                source=request.data.get("source", "web"),
                listing_id=request.data.get("listing_id"),
                lead_id=None,
                deal_id=request.data.get("deal_id"),
                location_id=request.data.get("location_id"),
                session_id=request.data.get("session_id", ""),
                payload=request.data,
                dedup_key=dedup_key,
                signature=request.headers.get("X-Signature", ""),
                raw_body=request.body,
            )
        except EventGatewayService.DuplicateEvent:
            return Response({"status": "duplicate", "dedup_key": dedup_key}, status=status.HTTP_200_OK)
        except EventGatewayService.InvalidSignature:
            return Response({"error": "invalid signature"}, status=status.HTTP_401_UNAUTHORIZED)

        # Also create/update lead locally for operational inbox
        serializer = LeadCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        data = serializer.validated_data
        lead_service = LeadService()
        lead = lead_service.create_lead(
            email=data["email"],
            phone=data.get("phone", ""),
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            source=data.get("source", "website"),
            utm_params={
                "utm_source": data.get("utm_source", ""),
                "utm_medium": data.get("utm_medium", ""),
                "utm_campaign": data.get("utm_campaign", ""),
                "utm_term": data.get("utm_term", ""),
                "utm_content": data.get("utm_content", ""),
            },
            gclid=data.get("gclid", ""),
            fbclid=data.get("fbclid", ""),
            consent_data=data.get("consent", {}),
        )

        return Response({"lead_id": str(lead.id), "status": "accepted", "dedup_key": dedup_key}, status=status.HTTP_201_CREATED)


class LeadCreateView(APIView):
    """Create a new lead."""
    permission_classes = [AllowAny]  # Public endpoint for forms
    throttle_scope = "lead_intake"
    throttle_classes = [ScopedRateThrottle]
    
    def post(self, request):
        serializer = LeadCreateSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        
        # Create lead
        lead_service = LeadService()
        lead = lead_service.create_lead(
            email=data["email"],
            phone=data.get("phone", ""),
            first_name=data.get("first_name", ""),
            last_name=data.get("last_name", ""),
            source=data.get("source", "website"),
            utm_params={
                "utm_source": data.get("utm_source", ""),
                "utm_medium": data.get("utm_medium", ""),
                "utm_campaign": data.get("utm_campaign", ""),
                "utm_term": data.get("utm_term", ""),
                "utm_content": data.get("utm_content", ""),
            },
            gclid=data.get("gclid", ""),
            fbclid=data.get("fbclid", ""),
            consent_data=data.get("consent", {}),
        )
        
        # Track event
        event_service = EventService()
        event_service.track_event(
            event_name="lead_submitted",
            event_type="form_submit",
            session_id=request.data.get("session_id"),
            lead_id=str(lead.id),
            properties={
                "form_id": data.get("form_id", ""),
                "form_name": data.get("form_name", ""),
            },
            utm_params={
                "utm_source": data.get("utm_source", ""),
                "utm_medium": data.get("utm_medium", ""),
                "utm_campaign": data.get("utm_campaign", ""),
            },
            gclid=data.get("gclid"),
            fbclid=data.get("fbclid"),
            ip_address=self._get_client_ip(request),
            user_agent=request.META.get("HTTP_USER_AGENT", ""),
        )
        
        # Queue async tasks - sync to all enabled CRMs and PM systems
        from integration_queue.tasks import sync_lead_to_crm_task, create_project_tasks_task
        sync_lead_to_crm_task.delay(str(lead.id))  # Syncs to all enabled CRMs
        create_project_tasks_task.delay(str(lead.id))  # Creates tasks in all enabled PM systems
        
        return Response(
            LeadSerializer(lead).data,
            status=status.HTTP_201_CREATED
        )
    
    def _get_client_ip(self, request):
        x_forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR")
        if x_forwarded_for:
            ip = x_forwarded_for.split(",")[0]
        else:
            ip = request.META.get("REMOTE_ADDR")
        return ip


class LeadListView(APIView):
    """List leads (authenticated only)."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        from core.permissions.rbac import has_permission
        from core.permissions.permissions import LEADS_READ
        
        if not has_permission(request.user, LEADS_READ):
            return Response(
                {"error": "Permission denied"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        leads = Lead.objects.all().order_by("-created_at")[:100]
        serializer = LeadSerializer(leads, many=True)
        return Response(serializer.data)


class LeadDetailView(APIView):
    """Get lead details."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, lead_id):
        from core.permissions.rbac import has_permission
        from core.permissions.permissions import LEADS_READ
        
        if not has_permission(request.user, LEADS_READ):
            return Response(
                {"error": "Permission denied"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        try:
            lead = Lead.objects.get(id=lead_id)
            serializer = LeadSerializer(lead)
            return Response(serializer.data)
        except Lead.DoesNotExist:
            return Response(
                {"error": "Lead not found"},
                status=status.HTTP_404_NOT_FOUND
            )

