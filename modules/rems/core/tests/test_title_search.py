"""
Tests for Title Search Request workflow.
"""
import pytest
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.models.title_search import TitleSearchRequest, TitleSearchCase, TitleSearchAuditEvent
from core.models.land_assets import Project, Parcel, Plot
from core.models.party import Party
from core.services.title_search_service import TitleSearchService

User = get_user_model()


class TitleSearchRequestTestCase(TestCase):
    """Test cases for Title Search Request workflow."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )
        self.party = Party.objects.create(
            email="client@example.com",
            phone="+254712345678",
            first_name="Test",
            last_name="Client"
        )
        self.project = Project.objects.create(
            name="Test Project",
            slug="test-project",
            county="Nairobi",
            is_active=True
        )
        self.parcel = Parcel.objects.create(
            project=self.project,
            parcel_number="P001",
            title_number="LR12345/678",
            acreage=Decimal("1.0"),
            tenure="freehold"
        )
    
    def test_create_title_search_request(self):
        """Test creating a title search request."""
        request = TitleSearchService.create_request(
            title_number="LR12345/678",
            registry_section="Nairobi",
            parcel=self.parcel,
            requestor=self.party,
            requestor_name="Test Client",
            requestor_email="client@example.com",
            requestor_phone="+254712345678",
            consent_granted=True,
            user=self.user
        )
        
        self.assertIsNotNone(request)
        self.assertEqual(request.title_number, "LR12345/678")
        self.assertEqual(request.status, "pending")
        self.assertTrue(request.consent_granted)
        self.assertEqual(request.total_amount, Decimal("700.00"))  # 500 + 200
        
        # Check case was created
        self.assertTrue(hasattr(request, "case"))
        self.assertEqual(request.case.case_status, "open")
    
    def test_confirm_payment(self):
        """Test confirming payment for title search."""
        request = TitleSearchService.create_request(
            title_number="LR12345/678",
            registry_section="Nairobi",
            parcel=self.parcel,
            requestor=self.party,
            requestor_name="Test Client",
            requestor_email="client@example.com",
            requestor_phone="+254712345678",
            consent_granted=True,
            user=self.user
        )
        
        TitleSearchService.confirm_payment(
            request,
            "MPESA123456",
            self.user
        )
        
        request.refresh_from_db()
        self.assertTrue(request.payment_confirmed)
        self.assertEqual(request.status, "payment_received")
        self.assertEqual(request.case.case_status, "in_progress")
    
    def test_upload_and_verify_certificate(self):
        """Test uploading and verifying certificate."""
        request = TitleSearchService.create_request(
            title_number="LR12345/678",
            registry_section="Nairobi",
            parcel=self.parcel,
            requestor=self.party,
            requestor_name="Test Client",
            requestor_email="client@example.com",
            requestor_phone="+254712345678",
            consent_granted=True,
            user=self.user
        )
        
        TitleSearchService.confirm_payment(request, "MPESA123456", self.user)
        TitleSearchService.upload_certificate(
            request,
            certificate_url="https://example.com/certificate.pdf",
            uploaded_by=self.user
        )
        
        request.refresh_from_db()
        self.assertEqual(request.status, "completed")
        self.assertEqual(request.case.case_status, "certificate_received")
        
        TitleSearchService.verify_certificate(request, self.user)
        
        request.refresh_from_db()
        self.assertTrue(request.certificate_verified)
        self.assertEqual(request.case.case_status, "closed")
    
    def test_can_proceed_to_contract(self):
        """Test checking if contract can be generated."""
        request = TitleSearchService.create_request(
            title_number="LR12345/678",
            registry_section="Nairobi",
            parcel=self.parcel,
            requestor=self.party,
            requestor_name="Test Client",
            requestor_email="client@example.com",
            requestor_phone="+254712345678",
            consent_granted=True,
            user=self.user
        )
        
        # Initially cannot proceed
        self.assertFalse(request.can_proceed_to_contract())
        
        # After payment, upload, and verification
        TitleSearchService.confirm_payment(request, "MPESA123456", self.user)
        TitleSearchService.upload_certificate(
            request,
            certificate_url="https://example.com/certificate.pdf",
            uploaded_by=self.user
        )
        TitleSearchService.verify_certificate(request, self.user)
        
        request.refresh_from_db()
        self.assertTrue(request.can_proceed_to_contract())
    
    def test_audit_events(self):
        """Test that audit events are created."""
        request = TitleSearchService.create_request(
            title_number="LR12345/678",
            registry_section="Nairobi",
            parcel=self.parcel,
            requestor=self.party,
            requestor_name="Test Client",
            requestor_email="client@example.com",
            requestor_phone="+254712345678",
            consent_granted=True,
            user=self.user
        )
        
        # Check audit event was created
        events = TitleSearchAuditEvent.objects.filter(search_request=request)
        self.assertTrue(events.exists())
        self.assertEqual(events.first().action_type, "created")





