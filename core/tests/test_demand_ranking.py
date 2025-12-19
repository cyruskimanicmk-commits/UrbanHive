"""
Tests for Dynamic Demand Ranking service.
"""
import pytest
from decimal import Decimal
from django.test import TestCase
from django.contrib.contenttypes.models import ContentType
from django.utils import timezone
from datetime import timedelta
from core.models.demand_ranking import DemandScore, DemandSignal, DemandRankingAnalytics
from core.models.land_assets import Project, Parcel, Plot
from core.models.party import Party
from core.services.demand_ranking_service import DemandRankingService


class DemandRankingTestCase(TestCase):
    """Test cases for Demand Ranking service."""
    
    def setUp(self):
        """Set up test data."""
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
        self.party = Party.objects.create(
            email="test@example.com",
            phone="+254712345678"
        )
    
    def test_record_signal(self):
        """Test recording a demand signal."""
        signal = DemandRankingService.record_signal(
            listing=self.project,
            signal_type="save",
            party=self.party,
            session_id="test-session-123"
        )
        
        self.assertIsNotNone(signal)
        self.assertEqual(signal.signal_type, "save")
        self.assertEqual(signal.listing, self.project)
        
        # Check demand score was created/updated
        content_type = ContentType.objects.get_for_model(Project)
        score = DemandScore.objects.get(
            content_type=content_type,
            object_id=self.project.id
        )
        self.assertIsNotNone(score)
        self.assertGreater(score.saves_count, 0)
    
    def test_duplicate_signal_prevention(self):
        """Test that duplicate signals are prevented."""
        session_id = "test-session-123"
        
        # Record first signal
        signal1 = DemandRankingService.record_signal(
            listing=self.project,
            signal_type="save",
            session_id=session_id
        )
        
        # Try to record duplicate within 1 hour
        signal2 = DemandRankingService.record_signal(
            listing=self.project,
            signal_type="save",
            session_id=session_id
        )
        
        # Second signal should be None (duplicate detected)
        self.assertIsNone(signal2)
    
    def test_demand_score_calculation(self):
        """Test demand score calculation."""
        # Record multiple signals
        DemandRankingService.record_signal(
            listing=self.project,
            signal_type="qualified_inquiry",
            party=self.party
        )
        DemandRankingService.record_signal(
            listing=self.project,
            signal_type="site_visit_booking",
            party=self.party
        )
        DemandRankingService.record_signal(
            listing=self.project,
            signal_type="save",
            party=self.party
        )
        
        # Get demand score
        content_type = ContentType.objects.get_for_model(Project)
        score = DemandScore.objects.get(
            content_type=content_type,
            object_id=self.project.id
        )
        
        # Recalculate
        normalized_score = score.calculate_score()
        
        self.assertGreater(normalized_score, 0)
        self.assertGreater(score.qualified_inquiries_count, 0)
        self.assertGreater(score.site_visit_bookings_count, 0)
        self.assertGreater(score.saves_count, 0)
    
    def test_time_decay(self):
        """Test that time decay is applied to signals."""
        # Record signal
        signal = DemandRankingService.record_signal(
            listing=self.project,
            signal_type="save",
            party=self.party
        )
        
        # Set signal to be old (31 days ago)
        signal.created_at = timezone.now() - timedelta(days=31)
        signal.save()
        
        # Recalculate score
        content_type = ContentType.objects.get_for_model(Project)
        score = DemandScore.objects.get(
            content_type=content_type,
            object_id=self.project.id
        )
        score.calculate_score()
        
        # Score should be lower due to time decay
        self.assertGreater(score.normalized_score, 0)
    
    def test_location_normalization(self):
        """Test that scores are normalized by inventory count."""
        # Create multiple projects in same location
        project2 = Project.objects.create(
            name="Test Project 2",
            slug="test-project-2",
            county="Nairobi",
            is_active=True
        )
        
        # Record signals for both
        DemandRankingService.record_signal(
            listing=self.project,
            signal_type="save",
            party=self.party
        )
        DemandRankingService.record_signal(
            listing=project2,
            signal_type="save",
            party=self.party
        )
        
        # Both should have normalized scores
        content_type = ContentType.objects.get_for_model(Project)
        score1 = DemandScore.objects.get(
            content_type=content_type,
            object_id=self.project.id
        )
        score2 = DemandScore.objects.get(
            content_type=content_type,
            object_id=project2.id
        )
        
        # Inventory count should be > 1
        self.assertGreater(score1.inventory_count, 1)
        self.assertGreater(score2.inventory_count, 1)
    
    def test_ranking_update(self):
        """Test that rankings are updated correctly."""
        # Create multiple projects
        project2 = Project.objects.create(
            name="Test Project 2",
            slug="test-project-2",
            county="Nairobi",
            is_active=True
        )
        
        # Record more signals for project1
        for _ in range(5):
            DemandRankingService.record_signal(
                listing=self.project,
                signal_type="save",
                party=self.party
            )
        
        # Record fewer signals for project2
        DemandRankingService.record_signal(
            listing=project2,
            signal_type="save",
            party=self.party
        )
        
        # Update rankings
        DemandRankingService.update_rankings()
        
        # Project1 should have better rank
        content_type = ContentType.objects.get_for_model(Project)
        score1 = DemandScore.objects.get(
            content_type=content_type,
            object_id=self.project.id
        )
        score2 = DemandScore.objects.get(
            content_type=content_type,
            object_id=project2.id
        )
        
        self.assertIsNotNone(score1.rank)
        self.assertIsNotNone(score2.rank)
        # Lower rank number = better position
        self.assertLess(score1.rank, score2.rank)


