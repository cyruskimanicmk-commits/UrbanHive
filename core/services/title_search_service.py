"""
Service for Title Search Request workflow.
"""
import logging
from decimal import Decimal
from django.utils import timezone
from core.models.title_search import (
    TitleSearchRequest,
    TitleSearchCase,
    TitleSearchAuditEvent,
)

logger = logging.getLogger(__name__)


class TitleSearchService:
    """Service for managing Title Search Requests."""
    
    # Official search fee (prescribed in Kenya Land Registration Regulations)
    OFFICIAL_SEARCH_FEE = Decimal("500.00")  # KES - adjust based on actual regulations
    SERVICE_FEE = Decimal("200.00")  # KES - transparent service fee
    
    @staticmethod
    def create_request(
        title_number,
        registry_section,
        parcel=None,
        plot=None,
        requestor=None,
        requestor_name="",
        requestor_email="",
        requestor_phone="",
        requestor_id_number="",
        consent_granted=False,
        ip_address=None,
        user=None
    ):
        """
        Create a new Title Search Request.
        """
        search_request = TitleSearchRequest.objects.create(
            title_number=title_number,
            registry_section=registry_section,
            parcel=parcel,
            plot=plot,
            requestor=requestor,
            requestor_name=requestor_name,
            requestor_email=requestor_email,
            requestor_phone=requestor_phone,
            requestor_id_number=requestor_id_number,
            consent_granted=consent_granted,
            consent_granted_at=timezone.now() if consent_granted else None,
            consent_ip_address=ip_address,
            official_search_fee=TitleSearchService.OFFICIAL_SEARCH_FEE,
            service_fee=TitleSearchService.SERVICE_FEE,
            total_amount=TitleSearchService.OFFICIAL_SEARCH_FEE + TitleSearchService.SERVICE_FEE,
            status="pending",
            created_by=user
        )
        
        # Create case record
        TitleSearchCase.objects.create(
            search_request=search_request,
            case_status="open"
        )
        
        logger.info(f"Created Title Search Request: {search_request.case_number}")
        return search_request
    
    @staticmethod
    def confirm_payment(search_request, payment_reference, confirmed_by, ip_address=None):
        """
        Confirm payment for title search request.
        """
        search_request.payment_reference = payment_reference
        search_request.payment_confirmed = True
        search_request.payment_confirmed_at = timezone.now()
        search_request.status = "payment_received"
        search_request.save()
        
        # Update case
        if hasattr(search_request, "case"):
            search_request.case.case_status = "in_progress"
            search_request.case.save()
        
        # Create audit event
        TitleSearchService.create_audit_event(
            search_request,
            "payment_received",
            confirmed_by,
            ip_address,
            action_details={"payment_reference": payment_reference}
        )
        
        logger.info(f"Payment confirmed for Title Search Request: {search_request.case_number}")
    
    @staticmethod
    def upload_certificate(search_request, certificate_file=None, certificate_url=None, uploaded_by=None, ip_address=None):
        """
        Upload official search certificate.
        """
        if certificate_file:
            search_request.official_certificate_file = certificate_file
        if certificate_url:
            search_request.official_certificate_url = certificate_url
        
        search_request.status = "completed"
        search_request.completed_at = timezone.now()
        search_request.save()
        
        # Update case
        if hasattr(search_request, "case"):
            search_request.case.case_status = "certificate_received"
            search_request.case.save()
        
        # Create audit event
        TitleSearchService.create_audit_event(
            search_request,
            "certificate_uploaded",
            uploaded_by,
            ip_address
        )
        
        logger.info(f"Certificate uploaded for Title Search Request: {search_request.case_number}")
    
    @staticmethod
    def verify_certificate(search_request, verified_by, ip_address=None):
        """
        Verify official search certificate.
        """
        if not search_request.official_certificate_url and not search_request.official_certificate_file:
            raise ValueError("No certificate uploaded")
        
        search_request.certificate_verified = True
        search_request.certificate_verified_at = timezone.now()
        search_request.certificate_verified_by = verified_by
        search_request.save()
        
        # Update case
        if hasattr(search_request, "case"):
            search_request.case.case_status = "closed"
            search_request.case.closed_at = timezone.now()
            search_request.case.save()
        
        # Create audit event
        TitleSearchService.create_audit_event(
            search_request,
            "certificate_verified",
            verified_by,
            ip_address
        )
        
        logger.info(f"Certificate verified for Title Search Request: {search_request.case_number}")
    
    @staticmethod
    def create_audit_event(search_request, action_type, performed_by=None, ip_address=None, user_agent=None, action_details=None):
        """
        Create an audit event for title search actions.
        """
        return TitleSearchAuditEvent.objects.create(
            search_request=search_request,
            action_type=action_type,
            performed_by=performed_by,
            ip_address=ip_address,
            user_agent=user_agent or "",
            action_details=action_details or {}
        )


