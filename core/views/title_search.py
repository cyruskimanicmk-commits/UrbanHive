"""
Views for Title Search Request workflow.
"""
import logging
from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated, AllowAny
from django.contrib.contenttypes.models import ContentType
from django.db import models
from core.models.title_search import (
    TitleSearchRequest,
    TitleSearchCase,
    TitleSearchAuditEvent,
)
from core.models.land_assets import Parcel, Plot
from core.models.party import Party
from core.serializers.title_search import (
    TitleSearchRequestSerializer,
    TitleSearchRequestCreateSerializer,
    TitleSearchCaseSerializer,
    TitleSearchAuditEventSerializer,
)
from core.services.title_search_service import TitleSearchService

logger = logging.getLogger(__name__)


class TitleSearchRequestViewSet(viewsets.ModelViewSet):
    """
    ViewSet for Title Search Requests.
    Public endpoint for creating requests, authenticated for management.
    """
    
    queryset = TitleSearchRequest.objects.all()
    serializer_class = TitleSearchRequestSerializer
    permission_classes = [AllowAny]  # Public for client self-service
    
    def get_permissions(self):
        """Override permissions for different actions."""
        if self.action in ["list", "retrieve", "create"]:
            return [AllowAny()]
        return [IsAuthenticated()]
    
    def get_serializer_class(self):
        """Use different serializer for create."""
        if self.action == "create":
            return TitleSearchRequestCreateSerializer
        return TitleSearchRequestSerializer
    
    def create(self, request, *args, **kwargs):
        """Create a new Title Search Request."""
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        
        # Get or create requestor party
        email = serializer.validated_data["requestor_email"]
        phone = serializer.validated_data["requestor_phone"]
        name = serializer.validated_data["requestor_name"]
        
        # Try to find existing party by email or phone
        requestor = Party.objects.filter(
            models.Q(email=email) | models.Q(phone=phone)
        ).first()
        
        if not requestor:
            # Create new party
            from django.db import models as db_models
            first_name, last_name = (name.split(" ", 1) + [""])[:2]
            requestor = Party.objects.create(
                email=email,
                phone=phone,
                first_name=first_name,
                last_name=last_name
            )
        
        # Get parcel or plot
        parcel = None
        plot = None
        if serializer.validated_data.get("parcel_id"):
            parcel = Parcel.objects.get(id=serializer.validated_data["parcel_id"])
        elif serializer.validated_data.get("plot_id"):
            plot = Plot.objects.get(id=serializer.validated_data["plot_id"])
            parcel = plot.parcel
        
        # Create request
        search_request = TitleSearchService.create_request(
            title_number=serializer.validated_data["title_number"],
            registry_section=serializer.validated_data.get("registry_section", ""),
            parcel=parcel,
            plot=plot,
            requestor=requestor,
            requestor_name=serializer.validated_data["requestor_name"],
            requestor_email=serializer.validated_data["requestor_email"],
            requestor_phone=serializer.validated_data["requestor_phone"],
            requestor_id_number=serializer.validated_data.get("requestor_id_number", ""),
            consent_granted=serializer.validated_data["consent_granted"],
            ip_address=request.META.get("REMOTE_ADDR"),
            user=request.user if request.user.is_authenticated else None
        )
        
        # Create audit event
        TitleSearchService.create_audit_event(
            search_request,
            "created",
            request.user if request.user.is_authenticated else None,
            request.META.get("REMOTE_ADDR"),
            request.META.get("HTTP_USER_AGENT", "")
        )
        
        response_serializer = TitleSearchRequestSerializer(search_request)
        return Response(response_serializer.data, status=status.HTTP_201_CREATED)
    
    @action(detail=True, methods=["post"])
    def confirm_payment(self, request, pk=None):
        """Confirm payment for title search request."""
        search_request = self.get_object()
        
        payment_reference = request.data.get("payment_reference")
        if not payment_reference:
            return Response(
                {"error": "payment_reference is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        TitleSearchService.confirm_payment(
            search_request,
            payment_reference,
            request.user,
            request.META.get("REMOTE_ADDR")
        )
        
        serializer = self.get_serializer(search_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def upload_certificate(self, request, pk=None):
        """Upload official search certificate (staff only)."""
        search_request = self.get_object()
        
        certificate_file = request.FILES.get("certificate_file")
        certificate_url = request.data.get("certificate_url")
        
        if not certificate_file and not certificate_url:
            return Response(
                {"error": "certificate_file or certificate_url is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        TitleSearchService.upload_certificate(
            search_request,
            certificate_file,
            certificate_url,
            request.user,
            request.META.get("REMOTE_ADDR")
        )
        
        serializer = self.get_serializer(search_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def verify_certificate(self, request, pk=None):
        """Verify official search certificate (staff only)."""
        search_request = self.get_object()
        
        TitleSearchService.verify_certificate(
            search_request,
            request.user,
            request.META.get("REMOTE_ADDR")
        )
        
        serializer = self.get_serializer(search_request)
        return Response(serializer.data)
    
    @action(detail=True, methods=["get"])
    def can_proceed_to_contract(self, request, pk=None):
        """Check if title search allows contract generation."""
        search_request = self.get_object()
        can_proceed = search_request.can_proceed_to_contract()
        
        return Response({
            "can_proceed": can_proceed,
            "blocks_sales": search_request.block_sales_progression(),
            "status": search_request.status,
            "certificate_verified": search_request.certificate_verified
        })


class TitleSearchCaseViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for Title Search Cases."""
    
    queryset = TitleSearchCase.objects.all()
    serializer_class = TitleSearchCaseSerializer
    permission_classes = [IsAuthenticated]


class TitleSearchAuditEventViewSet(viewsets.ReadOnlyModelViewSet):
    """ViewSet for Title Search Audit Events."""
    
    queryset = TitleSearchAuditEvent.objects.all()
    serializer_class = TitleSearchAuditEventSerializer
    permission_classes = [IsAuthenticated]
    
    def get_queryset(self):
        """Filter by search_request if provided."""
        queryset = super().get_queryset()
        search_request_id = self.request.query_params.get("search_request")
        if search_request_id:
            queryset = queryset.filter(search_request_id=search_request_id)
        return queryset.order_by("-performed_at")

