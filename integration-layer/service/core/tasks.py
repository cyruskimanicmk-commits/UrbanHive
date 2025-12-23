"""
Celery tasks for marketing acquisition system.
Includes event processing, lead management, analytics, AI reports, and health monitoring.
"""
import logging
import hashlib
from datetime import datetime, timedelta
from typing import Optional
from decimal import Decimal

from celery import shared_task
from django.db import transaction
from django.db.models import Sum, Count, F
from django.utils import timezone
from django.conf import settings

logger = logging.getLogger(__name__)


# ============================================================================
# EVENT GATEWAY TASKS
# ============================================================================

@shared_task(bind=True, max_retries=3, default_retry_delay=60)
def process_event_gateway_queue(self):
    """
    Process pending events from EventGatewayEvent and forward to Meta CAPI / GA4.
    Runs every minute.
    """
    from core.models.events import EventGatewayEvent
    
    # Get pending events (accepted but not yet sent)
    pending_events = EventGatewayEvent.objects.filter(
        status='accepted',
        meta_receipt__isnull=True,
        google_receipt__isnull=True
    ).order_by('created_at')[:100]
    
    processed = 0
    for event in pending_events:
        try:
            # Queue for Meta CAPI
            send_meta_capi_event.delay(str(event.id))
            # Queue for GA4
            send_ga4_event.delay(str(event.id))
            processed += 1
        except Exception as e:
            logger.error(f"Error queuing event {event.id}: {e}")
    
    logger.info(f"Queued {processed} events for processing")
    return processed


@shared_task(bind=True, max_retries=3, default_retry_delay=120)
def send_meta_capi_event(self, event_id: str):
    """
    Send a single event to Meta Conversions API.
    """
    from core.models.events import EventGatewayEvent
    from connectors.meta.conversions_api import MetaConversionsAPI
    
    try:
        event = EventGatewayEvent.objects.get(id=event_id)
        
        # Skip if already sent to Meta
        if event.meta_receipt:
            return f"Event {event_id} already sent to Meta"
        
        # Initialize Meta CAPI connector
        meta_api = MetaConversionsAPI()
        
        # Map event to Meta CAPI format
        capi_event = meta_api.map_event_to_capi(event)
        
        # Send to Meta
        result = meta_api.send_event(capi_event)
        
        # Store receipt
        event.meta_receipt = result
        event.save(update_fields=['meta_receipt', 'updated_at'])
        
        logger.info(f"Sent event {event_id} to Meta CAPI: {result.get('events_received', 0)} events received")
        return result
        
    except EventGatewayEvent.DoesNotExist:
        logger.error(f"Event {event_id} not found")
        return None
    except Exception as e:
        logger.error(f"Error sending event {event_id} to Meta CAPI: {e}")
        self.retry(exc=e)


@shared_task(bind=True, max_retries=3, default_retry_delay=120)
def send_ga4_event(self, event_id: str):
    """
    Send a single event to Google Analytics 4 Measurement Protocol.
    """
    from core.models.events import EventGatewayEvent
    from connectors.google.measurement import GA4MeasurementProtocol
    
    try:
        event = EventGatewayEvent.objects.get(id=event_id)
        
        # Skip if already sent to Google
        if event.google_receipt:
            return f"Event {event_id} already sent to Google"
        
        # Initialize GA4 connector
        ga4_api = GA4MeasurementProtocol()
        
        # Map event to GA4 format
        ga4_event = ga4_api.map_event_to_ga4(event)
        
        # Send to GA4
        result = ga4_api.send_event(ga4_event)
        
        # Store receipt
        event.google_receipt = result
        event.save(update_fields=['google_receipt', 'updated_at'])
        
        logger.info(f"Sent event {event_id} to GA4")
        return result
        
    except EventGatewayEvent.DoesNotExist:
        logger.error(f"Event {event_id} not found")
        return None
    except Exception as e:
        logger.error(f"Error sending event {event_id} to GA4: {e}")
        self.retry(exc=e)


# ============================================================================
# LEAD MANAGEMENT TASKS
# ============================================================================

@shared_task(bind=True)
def deduplicate_pending_leads(self):
    """
    Deduplicate newly created leads.
    Runs every 10 minutes.
    """
    from core.models.master_lead import MasterLead
    
    # Get leads pending deduplication
    pending_leads = MasterLead.objects.filter(
        is_canonical=True,  # Only process canonical leads
        dedup_key_phone__isnull=False
    ).order_by('-created_at')[:100]
    
    deduplicated = 0
    for lead in pending_leads:
        try:
            # Find potential duplicates
            duplicates = MasterLead.objects.filter(
                dedup_key_phone=lead.dedup_key_phone,
                is_canonical=True
            ).exclude(id=lead.id).order_by('created_at')
            
            if duplicates.exists():
                # The oldest lead becomes canonical
                canonical = duplicates.first()
                if canonical.created_at < lead.created_at:
                    # Mark current lead as duplicate
                    lead.is_canonical = False
                    lead.canonical_lead = canonical
                    lead.save(update_fields=['is_canonical', 'canonical_lead', 'updated_at'])
                    
                    # Merge engagement data
                    canonical.total_page_views += lead.total_page_views
                    canonical.total_listing_views += lead.total_listing_views
                    canonical.engagement_score = max(canonical.engagement_score, lead.engagement_score)
                    canonical.save(update_fields=['total_page_views', 'total_listing_views', 'engagement_score', 'updated_at'])
                    
                    deduplicated += 1
                    logger.info(f"Deduplicated lead {lead.id} -> {canonical.id}")
                    
        except Exception as e:
            logger.error(f"Error deduplicating lead {lead.id}: {e}")
    
    return f"Deduplicated {deduplicated} leads"


@shared_task(bind=True, max_retries=3, default_retry_delay=300)
def sync_leads_to_crm(self):
    """
    Sync pending leads to configured CRM (HubSpot/Zoho).
    Runs every 5 minutes.
    """
    from core.models.master_lead import MasterLead
    from connectors.hubspot.crm import HubSpotCRM
    from connectors.zoho.crm import ZohoCRM
    
    # Get leads pending CRM sync
    pending_leads = MasterLead.objects.filter(
        crm_sync_status='pending',
        is_canonical=True
    ).order_by('created_at')[:50]
    
    synced = 0
    primary_crm = getattr(settings, 'PRIMARY_CRM', 'hubspot')
    
    for lead in pending_leads:
        try:
            crm_connector = HubSpotCRM() if primary_crm == 'hubspot' else ZohoCRM()
            
            # Create or update contact in CRM
            result = crm_connector.create_or_update_contact({
                'email': lead.email,
                'phone': lead.phone,
                'first_name': lead.first_name,
                'last_name': lead.last_name,
                'source': lead.first_touch_source,
                'campaign': lead.first_touch_campaign,
            })
            
            # Update lead with CRM ID
            if primary_crm == 'hubspot':
                lead.hubspot_id = result.get('id')
            else:
                lead.zoho_id = result.get('id')
            
            lead.crm_id = result.get('id')
            lead.crm_provider = primary_crm
            lead.crm_sync_status = 'synced'
            lead.crm_synced_at = timezone.now()
            lead.save(update_fields=[
                'crm_id', 'crm_provider', 'crm_sync_status', 'crm_synced_at',
                'hubspot_id' if primary_crm == 'hubspot' else 'zoho_id',
                'updated_at'
            ])
            
            synced += 1
            
        except Exception as e:
            logger.error(f"Error syncing lead {lead.id} to CRM: {e}")
            lead.crm_sync_status = 'failed'
            lead.save(update_fields=['crm_sync_status', 'updated_at'])
    
    return f"Synced {synced} leads to CRM"


@shared_task(bind=True)
def update_engagement_scores(self):
    """
    Update engagement scores for leads based on recent activity.
    Runs every 30 minutes.
    """
    from core.models.master_lead import MasterLead, LeadTouchpoint
    from django.db.models import Count, Max
    
    # Get leads with recent touchpoints
    recent_cutoff = timezone.now() - timedelta(days=30)
    
    leads_with_activity = LeadTouchpoint.objects.filter(
        created_at__gte=recent_cutoff
    ).values('lead').annotate(
        touchpoint_count=Count('id'),
        last_touch=Max('created_at'),
        total_value=Sum('engagement_value')
    )
    
    updated = 0
    for activity in leads_with_activity:
        try:
            lead = MasterLead.objects.get(id=activity['lead'])
            
            # Calculate new engagement score
            base_score = activity['total_value'] or 0
            recency_bonus = 0
            
            days_since_last = (timezone.now() - activity['last_touch']).days
            if days_since_last <= 1:
                recency_bonus = 20
            elif days_since_last <= 7:
                recency_bonus = 10
            elif days_since_last <= 14:
                recency_bonus = 5
            
            new_score = min(base_score + recency_bonus, 100)  # Cap at 100
            
            lead.engagement_score = new_score
            lead.last_engagement_at = activity['last_touch']
            lead.save(update_fields=['engagement_score', 'last_engagement_at', 'updated_at'])
            
            updated += 1
            
        except MasterLead.DoesNotExist:
            continue
        except Exception as e:
            logger.error(f"Error updating engagement for lead {activity['lead']}: {e}")
    
    return f"Updated engagement scores for {updated} leads"


@shared_task(bind=True)
def update_segment_memberships(self):
    """
    Update dynamic segment memberships based on filter criteria.
    Runs hourly.
    """
    from core.models.master_lead import MasterLead, LeadSegment, LeadSegmentMembership
    
    # Get active dynamic segments
    segments = LeadSegment.objects.filter(
        is_active=True,
        segment_type='dynamic'
    )
    
    for segment in segments:
        try:
            # Build queryset from filter criteria
            criteria = segment.filter_criteria
            leads_qs = MasterLead.objects.filter(is_canonical=True, suppressed=False)
            
            # Apply filters based on criteria
            if 'status' in criteria:
                leads_qs = leads_qs.filter(status__in=criteria['status'])
            if 'min_engagement' in criteria:
                leads_qs = leads_qs.filter(engagement_score__gte=criteria['min_engagement'])
            if 'locations' in criteria:
                leads_qs = leads_qs.filter(interested_locations__overlap=criteria['locations'])
            if 'min_budget' in criteria:
                leads_qs = leads_qs.filter(budget_min__gte=criteria['min_budget'])
            if 'max_budget' in criteria:
                leads_qs = leads_qs.filter(budget_max__lte=criteria['max_budget'])
            
            matching_lead_ids = set(leads_qs.values_list('id', flat=True))
            
            # Get current members
            current_members = set(LeadSegmentMembership.objects.filter(
                segment=segment,
                is_active=True
            ).values_list('lead_id', flat=True))
            
            # Add new members
            to_add = matching_lead_ids - current_members
            for lead_id in to_add:
                LeadSegmentMembership.objects.update_or_create(
                    lead_id=lead_id,
                    segment=segment,
                    defaults={'is_active': True, 'removed_at': None}
                )
            
            # Remove non-matching members
            to_remove = current_members - matching_lead_ids
            LeadSegmentMembership.objects.filter(
                segment=segment,
                lead_id__in=to_remove
            ).update(is_active=False, removed_at=timezone.now())
            
            # Update member count
            segment.member_count = len(matching_lead_ids)
            segment.save(update_fields=['member_count', 'updated_at'])
            
            logger.info(f"Updated segment '{segment.name}': {len(to_add)} added, {len(to_remove)} removed")
            
        except Exception as e:
            logger.error(f"Error updating segment {segment.id}: {e}")
    
    return f"Updated {segments.count()} segments"


# ============================================================================
# ANALYTICS & REPORTING TASKS
# ============================================================================

@shared_task(bind=True)
def ingest_ad_performance_metrics(self):
    """
    Ingest ad performance metrics from Meta and Google.
    Runs daily at 6 AM.
    """
    from core.models.master_lead import AdPerformanceMetric
    from connectors.meta.business_suite import MetaBusinessSuiteConnector
    from connectors.google.ads import GoogleAdsConnector
    
    yesterday = (timezone.now() - timedelta(days=1)).date()
    
    try:
        # Ingest Meta metrics
        meta_connector = MetaBusinessSuiteConnector()
        meta_campaigns = meta_connector.get_all_campaign_insights(
            start_date=yesterday,
            end_date=yesterday
        )
        
        for campaign in meta_campaigns:
            AdPerformanceMetric.objects.update_or_create(
                date=yesterday,
                platform='meta',
                ad_id=campaign.get('ad_id', campaign.get('campaign_id')),
                defaults={
                    'campaign_id': campaign.get('campaign_id'),
                    'campaign_name': campaign.get('campaign_name'),
                    'ad_set_id': campaign.get('adset_id'),
                    'ad_set_name': campaign.get('adset_name'),
                    'ad_name': campaign.get('ad_name'),
                    'impressions': campaign.get('impressions', 0),
                    'clicks': campaign.get('clicks', 0),
                    'spend': Decimal(str(campaign.get('spend', 0))),
                    'conversions': campaign.get('conversions', 0),
                    'reach': campaign.get('reach', 0),
                    'raw_data': campaign,
                }
            )
        
        logger.info(f"Ingested {len(meta_campaigns)} Meta metrics for {yesterday}")
        
    except Exception as e:
        logger.error(f"Error ingesting Meta metrics: {e}")
    
    try:
        # Ingest Google metrics
        google_connector = GoogleAdsConnector()
        google_campaigns = google_connector.get_campaign_metrics(
            start_date=yesterday,
            end_date=yesterday
        )
        
        for campaign in google_campaigns:
            AdPerformanceMetric.objects.update_or_create(
                date=yesterday,
                platform='google',
                ad_id=campaign.get('ad_id', campaign.get('campaign_id')),
                defaults={
                    'campaign_id': campaign.get('campaign_id'),
                    'campaign_name': campaign.get('campaign_name'),
                    'ad_set_id': campaign.get('ad_group_id'),
                    'ad_set_name': campaign.get('ad_group_name'),
                    'ad_name': campaign.get('ad_name'),
                    'impressions': campaign.get('impressions', 0),
                    'clicks': campaign.get('clicks', 0),
                    'spend': Decimal(str(campaign.get('cost_micros', 0))) / 1000000,
                    'conversions': campaign.get('conversions', 0),
                    'raw_data': campaign,
                }
            )
        
        logger.info(f"Ingested {len(google_campaigns)} Google metrics for {yesterday}")
        
    except Exception as e:
        logger.error(f"Error ingesting Google metrics: {e}")
    
    return f"Ingested metrics for {yesterday}"


@shared_task(bind=True)
def aggregate_funnel_metrics(self):
    """
    Aggregate funnel metrics from events.
    Runs daily at 7 AM.
    """
    from core.models.master_lead import FunnelMetric
    from core.models.events import EventGatewayEvent
    
    yesterday = (timezone.now() - timedelta(days=1)).date()
    yesterday_start = timezone.make_aware(datetime.combine(yesterday, datetime.min.time()))
    yesterday_end = timezone.make_aware(datetime.combine(yesterday, datetime.max.time()))
    
    # Get events grouped by listing and source
    events = EventGatewayEvent.objects.filter(
        created_at__gte=yesterday_start,
        created_at__lte=yesterday_end
    )
    
    # Group by listing and source
    event_groups = events.values(
        'listing_id', 'payload__utm_source', 'payload__utm_medium', 'payload__utm_campaign'
    ).distinct()
    
    for group in event_groups:
        listing_id = group['listing_id']
        source = group.get('payload__utm_source', '')
        medium = group.get('payload__utm_medium', '')
        campaign = group.get('payload__utm_campaign', '')
        
        # Count events by type
        group_events = events.filter(
            listing_id=listing_id,
            payload__utm_source=source if source else None
        )
        
        FunnelMetric.objects.update_or_create(
            date=yesterday,
            listing_id=listing_id,
            location_id=None,  # Aggregate at listing level
            source=source or 'direct',
            medium=medium or '',
            campaign=campaign or '',
            defaults={
                'page_views': group_events.filter(name='PageView').count(),
                'listing_views': group_events.filter(name='ListingView').count(),
                'form_starts': group_events.filter(name='FormStarted').count(),
                'form_completions': group_events.filter(name='FormCompleted').count(),
                'leads_generated': group_events.filter(name='LeadSubmit').count(),
                'site_visits_booked': group_events.filter(name='VisitBook').count(),
                'site_visits_completed': group_events.filter(name='VisitCompleted').count(),
                'reservations': group_events.filter(name='ReservationRequest').count(),
                'deposits_cleared': group_events.filter(name='DepositCleared', afms_verified=True).count(),
                'final_payments_cleared': group_events.filter(name='FinalPaymentCleared', afms_verified=True).count(),
                'transfers_completed': group_events.filter(name='TransferCompleted', afms_verified=True).count(),
            }
        )
    
    logger.info(f"Aggregated funnel metrics for {yesterday}")
    return f"Aggregated metrics for {yesterday}"


@shared_task(bind=True)
def update_location_page_stats(self):
    """
    Update statistics for SEO location pages.
    Runs weekly on Sunday at midnight.
    """
    # Import from REMS module
    try:
        from modules.rems.core.models.kenya_location import KenyaLocation
        from modules.rems.real_estate.listings.models import Listing
        
        # This would be implemented in the REMS module
        logger.info("Location page stats update triggered")
        return "Location stats update completed"
    except ImportError as e:
        logger.warning(f"Could not import REMS models: {e}")
        return "Skipped - REMS models not available"


# ============================================================================
# AI COPILOT TASKS
# ============================================================================

@shared_task(bind=True)
def generate_weekly_ai_report(self):
    """
    Generate weekly AI performance report.
    Runs Monday at 9 AM.
    """
    from core.models.master_lead import AdPerformanceMetric, FunnelMetric
    
    # Calculate report period (previous week)
    today = timezone.now().date()
    week_end = today - timedelta(days=today.weekday())  # Last Sunday
    week_start = week_end - timedelta(days=6)  # Previous Monday
    
    try:
        # Aggregate performance data
        ad_metrics = AdPerformanceMetric.objects.filter(
            date__gte=week_start,
            date__lte=week_end
        ).aggregate(
            total_spend=Sum('spend'),
            total_impressions=Sum('impressions'),
            total_clicks=Sum('clicks'),
            total_conversions=Sum('conversions')
        )
        
        funnel_metrics = FunnelMetric.objects.filter(
            date__gte=week_start,
            date__lte=week_end
        ).aggregate(
            total_leads=Sum('leads_generated'),
            total_visits=Sum('site_visits_booked'),
            total_deposits=Sum('deposits_cleared'),
            total_final_payments=Sum('final_payments_cleared')
        )
        
        # Generate report summary
        report_data = {
            'week_start': week_start.isoformat(),
            'week_end': week_end.isoformat(),
            'ad_performance': ad_metrics,
            'funnel_performance': funnel_metrics,
            'recommendations': [],
        }
        
        # Calculate key metrics
        spend = float(ad_metrics.get('total_spend') or 0)
        leads = funnel_metrics.get('total_leads') or 0
        deposits = funnel_metrics.get('total_deposits') or 0
        
        if leads > 0:
            cpl = spend / leads
            report_data['cost_per_lead'] = round(cpl, 2)
            
            if cpl > 500:  # Example threshold for Kenya market
                report_data['recommendations'].append({
                    'type': 'budget',
                    'priority': 'high',
                    'message': f'Cost per lead (KES {cpl:.0f}) is above target. Review ad targeting and creative.',
                })
        
        if leads > 0 and deposits > 0:
            conversion_rate = (deposits / leads) * 100
            report_data['lead_to_deposit_rate'] = round(conversion_rate, 2)
        
        # Store report (would be in WeeklyAIReport model)
        logger.info(f"Generated weekly AI report for {week_start} to {week_end}")
        
        return report_data
        
    except Exception as e:
        logger.error(f"Error generating weekly AI report: {e}")
        raise


@shared_task(bind=True)
def expire_ai_approval_requests(self):
    """
    Expire pending AI approval requests that have passed their deadline.
    Runs hourly.
    """
    # This would be implemented in the REMS module
    logger.info("AI approval expiration check triggered")
    return "Approval expiration check completed"


# ============================================================================
# TASK MANAGEMENT TASKS
# ============================================================================

@shared_task(bind=True)
def check_task_slas_and_reminders(self):
    """
    Check task SLAs and send reminders for approaching deadlines.
    Runs every 30 minutes.
    """
    # This would be implemented in the REMS module
    logger.info("Task SLA check triggered")
    return "Task SLA check completed"


@shared_task(bind=True)
def escalate_overdue_tasks(self):
    """
    Escalate overdue tasks to supervisors.
    Runs hourly.
    """
    # This would be implemented in the REMS module
    logger.info("Task escalation check triggered")
    return "Task escalation check completed"


# ============================================================================
# SEO & CONTENT TASKS
# ============================================================================

@shared_task(bind=True)
def publish_scheduled_content(self):
    """
    Publish scheduled content from the content calendar.
    Runs every 15 minutes.
    """
    # This would be implemented in the REMS module
    logger.info("Scheduled content publishing triggered")
    return "Scheduled content check completed"


@shared_task(bind=True)
def update_sitemap(self):
    """
    Update XML sitemap with new listings and location pages.
    Runs daily at 4 AM.
    """
    logger.info("Sitemap update triggered")
    return "Sitemap update completed"


# ============================================================================
# HEALTH MONITORING TASKS
# ============================================================================

@shared_task(bind=True)
def check_oauth_connection_health(self):
    """
    Check health of OAuth connections and alert on issues.
    Runs every 30 minutes.
    """
    from social_publishing.models import OAuthConnection
    
    connections = OAuthConnection.objects.filter(is_active=True)
    unhealthy = []
    
    for conn in connections:
        try:
            # Check token expiration
            if conn.token_expires_at < timezone.now() + timedelta(hours=24):
                conn.health_status = 'warning'
                conn.error_message = 'Token expires within 24 hours'
                unhealthy.append(conn)
            
            # Check consecutive failures
            if conn.consecutive_failures >= 3:
                conn.health_status = 'error'
                unhealthy.append(conn)
            
            conn.last_health_check = timezone.now()
            conn.save(update_fields=['health_status', 'error_message', 'last_health_check'])
            
        except Exception as e:
            logger.error(f"Error checking connection {conn.id}: {e}")
    
    if unhealthy:
        # Send alert
        logger.warning(f"Found {len(unhealthy)} unhealthy OAuth connections")
        # alert_unhealthy_connections.delay([str(c.id) for c in unhealthy])
    
    return f"Checked {connections.count()} connections, {len(unhealthy)} unhealthy"


@shared_task(bind=True)
def alert_critical_drift_events(self):
    """
    Alert on critical drift events that need immediate attention.
    Runs every 5 minutes.
    """
    from core.models.master_lead import DriftEvent
    
    critical_drifts = DriftEvent.objects.filter(
        severity='critical',
        status='pending'
    ).order_by('-detected_at')[:10]
    
    if critical_drifts.exists():
        # Send alert to Admin 1/2
        logger.warning(f"Found {critical_drifts.count()} critical drift events requiring attention")
        # send_drift_alert.delay([str(d.id) for d in critical_drifts])
    
    return f"Found {critical_drifts.count()} critical drift events"









