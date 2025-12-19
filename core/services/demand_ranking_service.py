"""
Service for calculating and managing demand ranking.
"""
import logging
import hashlib
from datetime import timedelta
from decimal import Decimal
from django.utils import timezone
from django.db.models import Count, Q, Sum
from django.core.cache import cache
from django.contrib.contenttypes.models import ContentType
from core.models.demand_ranking import DemandScore, DemandSignal, DemandRankingAnalytics
from core.models.land_assets import Project, Parcel, Plot

logger = logging.getLogger(__name__)


class DemandRankingService:
    """Service for demand ranking calculations and management."""
    
    @staticmethod
    def record_signal(
        listing,
        signal_type,
        party=None,
        session_id=None,
        ip_address=None,
        user_agent=None
    ):
        """
        Record a demand signal with gaming resistance.
        
        Args:
            listing: Project, Parcel, or Plot instance
            signal_type: Type of signal (from DemandSignal.SIGNAL_TYPES)
            party: Optional Party instance
            session_id: Optional session ID
            ip_address: Optional IP address
            user_agent: Optional user agent
        """
        # Create duplicate check hash
        hash_input = f"{ContentType.objects.get_for_model(listing).id}_{listing.id}_{signal_type}_{session_id or ''}_{ip_address or ''}"
        duplicate_hash = hashlib.sha256(hash_input.encode()).hexdigest()
        
        # Check for recent duplicate (within 1 hour)
        one_hour_ago = timezone.now() - timedelta(hours=1)
        duplicate = DemandSignal.objects.filter(
            duplicate_check_hash=duplicate_hash,
            created_at__gte=one_hour_ago
        ).exists()
        
        if duplicate:
            logger.debug(f"Duplicate signal detected: {duplicate_hash}")
            return None
        
        # Create signal
        signal = DemandSignal.objects.create(
            content_type=ContentType.objects.get_for_model(listing),
            object_id=listing.id,
            signal_type=signal_type,
            party=party,
            session_id=session_id or "",
            duplicate_check_hash=duplicate_hash,
            ip_address=ip_address,
            user_agent=user_agent or ""
        )
        
        # Update demand score
        DemandRankingService.update_demand_score(listing)
        
        return signal
    
    @staticmethod
    def update_demand_score(listing):
        """
        Update or create demand score for a listing.
        """
        content_type = ContentType.objects.get_for_model(listing)
        
        # Get or create demand score
        demand_score, created = DemandScore.objects.get_or_create(
            content_type=content_type,
            object_id=listing.id,
            defaults={
                "location": DemandRankingService._get_location(listing),
                "inventory_count": 1
            }
        )
        
        # Update inventory count (normalize by location)
        location = DemandRankingService._get_location(listing)
        inventory_count = DemandRankingService._get_inventory_count(listing, location)
        demand_score.location = location
        demand_score.inventory_count = inventory_count
        
        # Calculate signal counts with time windows
        now = timezone.now()
        signals_7d = DemandSignal.objects.filter(
            content_type=content_type,
            object_id=listing.id,
            created_at__gte=now - timedelta(days=7),
            is_valid=True
        )
        signals_30d = DemandSignal.objects.filter(
            content_type=content_type,
            object_id=listing.id,
            created_at__gte=now - timedelta(days=30),
            is_valid=True
        )
        signals_90d = DemandSignal.objects.filter(
            content_type=content_type,
            object_id=listing.id,
            created_at__gte=now - timedelta(days=90),
            is_valid=True
        )
        
        # Count by signal type
        demand_score.qualified_inquiries_count = signals_90d.filter(
            signal_type="qualified_inquiry"
        ).count()
        demand_score.site_visit_bookings_count = signals_90d.filter(
            signal_type="site_visit_booking"
        ).count()
        demand_score.reservation_holds_count = signals_90d.filter(
            signal_type="reservation_hold"
        ).count()
        demand_score.deposit_receipts_count = signals_90d.filter(
            signal_type="deposit_receipt"
        ).count()
        demand_score.crm_stage_progression_count = signals_90d.filter(
            signal_type="crm_stage_progression"
        ).count()
        
        demand_score.saves_count = signals_30d.filter(signal_type="save").count()
        demand_score.map_pin_clicks_count = signals_30d.filter(
            signal_type="map_pin_click"
        ).count()
        demand_score.phone_taps_count = signals_30d.filter(
            signal_type="phone_tap"
        ).count()
        demand_score.whatsapp_starts_count = signals_30d.filter(
            signal_type="whatsapp_start"
        ).count()
        demand_score.repeat_searches_count = signals_30d.filter(
            signal_type="repeat_search"
        ).count()
        
        # Time windows
        demand_score.signals_7d = signals_7d.count()
        demand_score.signals_30d = signals_30d.count()
        demand_score.signals_90d = signals_90d.count()
        
        # Last signal
        last_signal = signals_90d.order_by("-created_at").first()
        if last_signal:
            demand_score.last_signal_at = last_signal.created_at
        
        # Apply exploration boost for new listings (if signals < 10)
        if demand_score.signals_90d.count() < 10:
            demand_score.exploration_boost = Decimal("5.0")
        else:
            demand_score.exploration_boost = Decimal("0")
        
        # Calculate score
        demand_score.calculate_score()
        
        # Update analytics
        DemandRankingService._update_analytics(demand_score)
        
        return demand_score
    
    @staticmethod
    def _get_location(listing):
        """Get location string for listing."""
        if isinstance(listing, Plot):
            return listing.parcel.project.county or "Unknown"
        elif isinstance(listing, Parcel):
            return listing.project.county or "Unknown"
        elif isinstance(listing, Project):
            return listing.county or "Unknown"
        return "Unknown"
    
    @staticmethod
    def _get_inventory_count(listing, location):
        """Get inventory count for location normalization."""
        if isinstance(listing, Plot):
            # Count available plots in same location
            return Plot.objects.filter(
                parcel__project__county=location,
                inventory__status="available"
            ).count() or 1
        elif isinstance(listing, Parcel):
            return Parcel.objects.filter(
                project__county=location
            ).count() or 1
        elif isinstance(listing, Project):
            return Project.objects.filter(
                county=location,
                is_active=True
            ).count() or 1
        return 1
    
    @staticmethod
    def _update_analytics(demand_score):
        """Update ranking analytics."""
        analytics, created = DemandRankingAnalytics.objects.get_or_create(
            demand_score=demand_score
        )
        
        # Calculate contributions
        strong_signals = (
            demand_score.qualified_inquiries_count * 10 +
            demand_score.site_visit_bookings_count * 15 +
            demand_score.reservation_holds_count * 20 +
            demand_score.deposit_receipts_count * 25 +
            demand_score.crm_stage_progression_count * 12
        )
        
        soft_signals = (
            demand_score.saves_count * 2 +
            demand_score.map_pin_clicks_count * 1 +
            demand_score.phone_taps_count * 3 +
            demand_score.whatsapp_starts_count * 4 +
            demand_score.repeat_searches_count * 2
        )
        
        analytics.strong_signals_contribution = Decimal(str(strong_signals))
        analytics.soft_signals_contribution = Decimal(str(soft_signals))
        analytics.exploration_boost_applied = demand_score.exploration_boost
        analytics.manual_boost_applied = demand_score.manual_boost
        
        # Time decay factor
        if demand_score.last_signal_at:
            days_since = (timezone.now() - demand_score.last_signal_at).days
            import math
            analytics.time_decay_factor = Decimal(str(math.exp(-days_since / 30.0)))
        else:
            analytics.time_decay_factor = Decimal("0")
        
        # Normalization factor
        if demand_score.inventory_count > 0:
            import math
            analytics.normalization_factor = Decimal(str(math.sqrt(demand_score.inventory_count)))
        else:
            analytics.normalization_factor = Decimal("1")
        
        analytics.save()
    
    @staticmethod
    def recalculate_all_scores():
        """Recalculate all demand scores (for periodic task)."""
        # Recalculate for all Projects
        for project in Project.objects.filter(is_active=True):
            DemandRankingService.update_demand_score(project)
        
        # Recalculate for all Parcels
        for parcel in Parcel.objects.all():
            DemandRankingService.update_demand_score(parcel)
        
        # Recalculate for all Plots
        for plot in Plot.objects.all():
            DemandRankingService.update_demand_score(plot)
        
        # Update rankings
        DemandRankingService.update_rankings()
    
    @staticmethod
    def update_rankings():
        """Update rank positions for all listings."""
        # Update by location
        locations = DemandScore.objects.values_list("location", flat=True).distinct()
        
        for location in locations:
            scores = DemandScore.objects.filter(
                location=location
            ).order_by("-normalized_score")
            
            rank = 1
            for score in scores:
                score.previous_rank = score.rank
                score.rank = rank
                score.rank_change = (score.previous_rank or rank) - rank if score.previous_rank else 0
                score.save()
                rank += 1
    
    @staticmethod
    def get_ranked_listings(location=None, limit=50):
        """
        Get ranked listings for website display.
        
        Args:
            location: Optional location filter
            limit: Maximum number of results
        """
        queryset = DemandScore.objects.select_related().order_by("-normalized_score")
        
        if location:
            queryset = queryset.filter(location=location)
        
        return queryset[:limit]


