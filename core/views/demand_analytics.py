"""
Views for Demand Analytics Dashboard.
Shows ranking drivers per listing so managers can explain why items rise or fall.
"""
import logging
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django.contrib.contenttypes.models import ContentType
from core.models.demand_ranking import DemandScore, DemandRankingAnalytics
from core.models.land_assets import Project, Parcel, Plot
from core.serializers.demand_ranking import (
    DemandScoreSerializer,
    DemandRankingAnalyticsSerializer,
)
from core.services.demand_ranking_service import DemandRankingService

logger = logging.getLogger(__name__)


class DemandAnalyticsViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for Demand Analytics Dashboard.
    Shows ranking drivers per listing.
    """
    queryset = DemandScore.objects.all()
    serializer_class = DemandScoreSerializer
    permission_classes = [permissions.IsAuthenticated]
    
    @action(detail=True, methods=["get"])
    def ranking_drivers(self, request, pk=None):
        """
        Get ranking drivers for a specific listing.
        Shows why the listing rises or falls in ranking.
        """
        demand_score = self.get_object()
        
        # Get analytics
        analytics = DemandRankingAnalytics.objects.filter(
            demand_score=demand_score
        ).first()
        
        # Build response
        response_data = {
            "listing": {
                "type": demand_score.content_type.model,
                "id": str(demand_score.object_id),
            },
            "current_rank": demand_score.rank,
            "previous_rank": demand_score.previous_rank,
            "rank_change": demand_score.rank_change,
            "current_score": float(demand_score.normalized_score),
            "drivers": {
                "strong_signals": {
                    "contribution": float(analytics.strong_signals_contribution) if analytics else 0,
                    "breakdown": {
                        "qualified_inquiries": demand_score.qualified_inquiries_count,
                        "site_visit_bookings": demand_score.site_visit_bookings_count,
                        "reservation_holds": demand_score.reservation_holds_count,
                        "deposit_receipts": demand_score.deposit_receipts_count,
                        "crm_stage_progression": demand_score.crm_stage_progression_count,
                    }
                },
                "soft_signals": {
                    "contribution": float(analytics.soft_signals_contribution) if analytics else 0,
                    "breakdown": {
                        "saves": demand_score.saves_count,
                        "map_pin_clicks": demand_score.map_pin_clicks_count,
                        "phone_taps": demand_score.phone_taps_count,
                        "whatsapp_starts": demand_score.whatsapp_starts_count,
                        "repeat_searches": demand_score.repeat_searches_count,
                    }
                },
                "time_decay_factor": float(analytics.time_decay_factor) if analytics else 1.0,
                "normalization_factor": float(analytics.normalization_factor) if analytics else 1.0,
                "exploration_boost": float(demand_score.exploration_boost),
                "manual_boost": float(demand_score.manual_boost),
            },
            "trend": analytics.score_trend if analytics else "stable",
            "signals_7d": demand_score.signals_7d,
            "signals_30d": demand_score.signals_30d,
            "signals_90d": demand_score.signals_90d,
            "last_signal_at": demand_score.last_signal_at.isoformat() if demand_score.last_signal_at else None,
        }
        
        if analytics:
            response_data["drivers"]["score_7d_ago"] = float(analytics.score_7d_ago) if analytics.score_7d_ago else None
            response_data["drivers"]["score_30d_ago"] = float(analytics.score_30d_ago) if analytics.score_30d_ago else None
        
        return Response(response_data)
    
    @action(detail=False, methods=["get"])
    def by_location(self, request):
        """
        Get demand analytics by location (Machakos Matatuu, Kiambu Juja Farm, Ruiru, Gatundu).
        """
        location = request.query_params.get("location", "")
        
        queryset = self.get_queryset()
        if location:
            queryset = queryset.filter(location__icontains=location)
        
        queryset = queryset.order_by("-normalized_score")
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            "location": location,
            "listings": serializer.data,
            "count": len(serializer.data)
        })
    
    @action(detail=False, methods=["get"])
    def top_ranked(self, request):
        """
        Get top ranked listings.
        """
        limit = int(request.query_params.get("limit", 20))
        location = request.query_params.get("location")
        
        queryset = self.get_queryset().order_by("rank")
        if location:
            queryset = queryset.filter(location__icontains=location)
        
        queryset = queryset[:limit]
        serializer = self.get_serializer(queryset, many=True)
        
        return Response({
            "top_ranked": serializer.data,
            "count": len(serializer.data)
        })
    
    @action(detail=False, methods=["get"])
    def rising_falling(self, request):
        """
        Get listings that are rising or falling in ranking.
        """
        trend = request.query_params.get("trend", "rising")  # rising or falling
        
        queryset = self.get_queryset()
        
        if trend == "rising":
            queryset = queryset.filter(rank_change__lt=0).order_by("rank_change")
        else:
            queryset = queryset.filter(rank_change__gt=0).order_by("-rank_change")
        
        serializer = self.get_serializer(queryset, many=True)
        return Response({
            "trend": trend,
            "listings": serializer.data,
            "count": len(serializer.data)
        })


