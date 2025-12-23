"""
Tests for Listing Readiness Gate.
"""
import pytest
from decimal import Decimal
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.utils import timezone
from core.models.land_assets import Project, Parcel, Plot

User = get_user_model()


class ListingReadinessGateTestCase(TestCase):
    """Test cases for Listing Readiness Gate."""
    
    def setUp(self):
        """Set up test data."""
        self.user = User.objects.create_user(
            email="test@example.com",
            password="testpass123"
        )
        self.project = Project.objects.create(
            name="Test Project",
            slug="test-project",
            county="Nairobi",
            is_active=True,
            legal_status="approved",
            planning_status="approved"
        )
        self.parcel = Parcel.objects.create(
            project=self.project,
            parcel_number="P001",
            title_number="LR12345/678",
            acreage=Decimal("1.0"),
            tenure="freehold",
            legal_status="approved",
            planning_status="approved"
        )
        self.plot = Plot.objects.create(
            parcel=self.parcel,
            plot_number="PL001",
            legal_status="approved",
            planning_status="approved",
            beacons_installed=True,
            access_road_ready=True,
            internal_handover_ready=True
        )
    
    def test_can_be_publicly_listed_fails_without_ownership_verification(self):
        """Test that listing cannot be public without ownership verification."""
        self.plot.ownership_evidence_verified = False
        self.plot.internal_due_diligence_complete = True
        self.plot.save()
        
        self.assertFalse(self.plot.can_be_publicly_listed())
    
    def test_can_be_publicly_listed_fails_without_due_diligence(self):
        """Test that listing cannot be public without due diligence."""
        self.plot.ownership_evidence_verified = True
        self.plot.internal_due_diligence_complete = False
        self.plot.save()
        
        self.assertFalse(self.plot.can_be_publicly_listed())
    
    def test_can_be_publicly_listed_succeeds(self):
        """Test that listing can be public when all requirements met."""
        self.plot.ownership_evidence_verified = True
        self.plot.internal_due_diligence_complete = True
        self.plot.save()
        
        self.assertTrue(self.plot.can_be_publicly_listed())
    
    def test_pass_listing_readiness_gate(self):
        """Test passing the listing readiness gate."""
        self.plot.ownership_evidence_verified = True
        self.plot.internal_due_diligence_complete = True
        self.plot.save()
        
        success, message = self.plot.pass_listing_readiness_gate(
            verified_by=self.user,
            completed_by=self.user
        )
        
        self.assertTrue(success)
        self.plot.refresh_from_db()
        self.assertTrue(self.plot.listing_readiness_gate_passed)
        self.assertTrue(self.plot.is_publicly_listed)
        self.assertIsNotNone(self.plot.publicly_listed_at)
    
    def test_pass_listing_readiness_gate_fails_without_requirements(self):
        """Test that gate cannot be passed without requirements."""
        self.plot.ownership_evidence_verified = False
        self.plot.internal_due_diligence_complete = False
        self.plot.save()
        
        success, message = self.plot.pass_listing_readiness_gate(
            verified_by=self.user,
            completed_by=self.user
        )
        
        self.assertFalse(success)
        self.assertIn("Ownership evidence", message)





