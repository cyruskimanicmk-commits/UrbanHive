"""
Serializers for Demand Ranking.
"""
from rest_framework import serializers
from core.models.demand_ranking import DemandScore, DemandSignal, DemandRankingAnalytics


class DemandScoreSerializer(serializers.ModelSerializer):
    """Serializer for Demand Score."""
    
    listing_type = serializers.CharField(source="content_type.model", read_only=True)
    listing_id = serializers.UUIDField(source="object_id", read_only=True)
    
    class Meta:
        model = DemandScore
        fields = [
            "id",
            "listing_type",
            "listing_id",
            "location",
            "inventory_count",
            "score",
            "normalized_score",
            "qualified_inquiries_count",
            "site_visit_bookings_count",
            "reservation_holds_count",
            "deposit_receipts_count",
            "crm_stage_progression_count",
            "saves_count",
            "map_pin_clicks_count",
            "phone_taps_count",
            "whatsapp_starts_count",
            "repeat_searches_count",
            "last_signal_at",
            "signals_7d",
            "signals_30d",
            "signals_90d",
            "exploration_boost",
            "manual_boost",
            "manual_boost_reason",
            "rank",
            "previous_rank",
            "rank_change",
            "calculated_at",
        ]
        read_only_fields = [
            "id",
            "score",
            "normalized_score",
            "calculated_at",
        ]


class DemandRankingAnalyticsSerializer(serializers.ModelSerializer):
    """Serializer for Demand Ranking Analytics."""
    
    demand_score = DemandScoreSerializer(read_only=True)
    
    class Meta:
        model = DemandRankingAnalytics
        fields = [
            "id",
            "demand_score",
            "strong_signals_contribution",
            "soft_signals_contribution",
            "time_decay_factor",
            "normalization_factor",
            "exploration_boost_applied",
            "manual_boost_applied",
            "score_7d_ago",
            "score_30d_ago",
            "score_trend",
            "calculated_at",
        ]
        read_only_fields = ["id", "calculated_at"]


class DemandSignalSerializer(serializers.ModelSerializer):
    """Serializer for Demand Signal."""
    
    class Meta:
        model = DemandSignal
        fields = [
            "id",
            "signal_type",
            "signal_value",
            "party",
            "session_id",
            "is_valid",
            "created_at",
        ]
        read_only_fields = ["id", "created_at", "is_valid"]


