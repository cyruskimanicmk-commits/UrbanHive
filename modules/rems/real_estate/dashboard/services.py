"""
Service for calculating real-time KPIs.
"""
import logging
from datetime import datetime, timedelta
from django.utils import timezone
from django.db.models import Count, Q, Avg
from django.db.models.functions import TruncMinute
from real_estate.leads.models import Lead
try:
    from accounting.analytics.models import Event, DailyKPI
    ANALYTICS_AVAILABLE = True
except (ImportError, RuntimeError):
    # Fallback if AFMS analytics is not available or not in INSTALLED_APPS
    Event = None
    DailyKPI = None
    ANALYTICS_AVAILABLE = False

logger = logging.getLogger(__name__)


def calculate_realtime_kpis(time_window_minutes: int = 60) -> dict:
    """
    Calculate real-time KPIs for dashboard.
    
    Args:
        time_window_minutes: Time window in minutes for calculations (default: 60)
    
    Returns:
        Dictionary containing KPI values
    """
    now = timezone.now()
    time_window_start = now - timedelta(minutes=time_window_minutes)
    
    try:
        # Leads per minute (last N minutes)
        recent_leads = Lead.objects.filter(
            created_at__gte=time_window_start,
            is_deleted=False,
        )
        total_recent_leads = recent_leads.count()
        leads_per_minute = total_recent_leads / time_window_minutes if time_window_minutes > 0 else 0
        
        # Conversion rate (last N minutes)
        converted_leads = recent_leads.filter(status="converted").count()
        conversion_rate = (
            (converted_leads / total_recent_leads * 100)
            if total_recent_leads > 0
            else 0
        )
        
        # Total leads today
        today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
        total_leads_today = Lead.objects.filter(
            created_at__gte=today_start,
            is_deleted=False,
        ).count()
        
        # Converted leads today
        converted_today = Lead.objects.filter(
            created_at__gte=today_start,
            status="converted",
            is_deleted=False,
        ).count()
        
        # Conversion rate today
        conversion_rate_today = (
            (converted_today / total_leads_today * 100)
            if total_leads_today > 0
            else 0
        )
        
        # Leads by source (last hour)
        leads_by_source = recent_leads.values("lead_source").annotate(
            count=Count("id")
        ).order_by("-count")
        
        # Events per minute (last N minutes)
        if ANALYTICS_AVAILABLE and Event:
            recent_events = Event.objects.filter(
                timestamp__gte=time_window_start
            )
            total_recent_events = recent_events.count()
            events_per_minute = total_recent_events / time_window_minutes if time_window_minutes > 0 else 0
            
            # Conversion events (last N minutes)
            conversion_events = recent_events.filter(event_type="conversion").count()
            
            # Active sessions (last 5 minutes)
            active_session_window = now - timedelta(minutes=5)
            active_sessions = Event.objects.filter(
                timestamp__gte=active_session_window
            ).values("session_id").distinct().count()
        else:
            total_recent_events = 0
            events_per_minute = 0
            conversion_events = 0
            active_sessions = 0
        
        # Average time to conversion (today)
        today_conversions = Lead.objects.filter(
            created_at__gte=today_start,
            status="converted",
            is_deleted=False,
        ).exclude(updated_at__isnull=True)
        
        if today_conversions.exists():
            # Calculate average time between creation and conversion
            from django.db.models import F
            conversions_with_time = today_conversions.annotate(
                time_to_convert=(F("updated_at") - F("created_at"))
            )
            avg_time_to_convert = conversions_with_time.aggregate(
                avg_time=Avg("time_to_convert")
            )["avg_time"]
            
            if avg_time_to_convert:
                avg_time_to_convert_seconds = avg_time_to_convert.total_seconds()
            else:
                avg_time_to_convert_seconds = None
        else:
            avg_time_to_convert_seconds = None
        
        # Consent rate (today)
        from consent.models import Consent
        today_consents = Consent.objects.filter(
            timestamp__gte=today_start
        )
        granted_consents = today_consents.filter(status="granted").count()
        total_consents = today_consents.count()
        consent_rate = (
            (granted_consents / total_consents * 100)
            if total_consents > 0
            else 0
        )
        
        # Build KPIs dictionary
        kpis = {
            "timestamp": now.isoformat(),
            "time_window_minutes": time_window_minutes,
            "leads": {
                "per_minute": round(leads_per_minute, 2),
                "total_recent": total_recent_leads,
                "total_today": total_leads_today,
                "converted_today": converted_today,
                "by_source": list(leads_by_source),
            },
            "conversion": {
                "rate_recent": round(conversion_rate, 2),
                "rate_today": round(conversion_rate_today, 2),
                "count_recent": converted_leads,
                "count_today": converted_today,
                "avg_time_to_convert_seconds": (
                    round(avg_time_to_convert_seconds, 2)
                    if avg_time_to_convert_seconds
                    else None
                ),
            },
            "events": {
                "per_minute": round(events_per_minute, 2),
                "total_recent": total_recent_events,
                "conversions_recent": conversion_events,
            },
            "sessions": {
                "active": active_sessions,
            },
            "consent": {
                "rate_today": round(consent_rate, 2),
                "granted_today": granted_consents,
                "total_today": total_consents,
            },
        }
        
        return kpis
        
    except Exception as e:
        logger.error(f"Error calculating real-time KPIs: {str(e)}", exc_info=True)
        return {
            "timestamp": now.isoformat(),
            "error": str(e),
            "leads": {"per_minute": 0, "total_recent": 0},
            "conversion": {"rate_recent": 0, "rate_today": 0},
            "events": {"per_minute": 0, "total_recent": 0},
            "sessions": {"active": 0},
            "consent": {"rate_today": 0},
        }

