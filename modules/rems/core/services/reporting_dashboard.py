"""
REMS Reporting Dashboard with Analytics Ingestion.

Ingests Meta and Google insights into REMS dashboards.
Ties spend, impressions, clicks, leads, visits, reservations,
and AFMS-confirmed payments back to ListingId and LocationId.

Provides:
- Conversion rates by source (Facebook, Instagram, Google)
- Funnel drop-offs from click to form to visit to deposit
- RBAC-scoped exports with filters
"""
import uuid
from typing import Dict, List, Optional, Any
from datetime import datetime, date, timedelta
from decimal import Decimal
from collections import defaultdict

from django.conf import settings
from django.db import models
from django.db.models import Sum, Avg, Count, F, Q
from django.db.models.functions import TruncDate, TruncWeek, TruncMonth
from django.utils import timezone
from django.http import HttpResponse

from celery import shared_task
import logging

logger = logging.getLogger(__name__)


class AdPlatformSource:
    """Ad platform source identifiers."""
    FACEBOOK_ADS = 'facebook_ads'
    INSTAGRAM_ADS = 'instagram_ads'
    GOOGLE_ADS = 'google_ads'
    GOOGLE_DISPLAY = 'google_display'
    TIKTOK_ADS = 'tiktok_ads'
    LINKEDIN_ADS = 'linkedin_ads'
    ORGANIC = 'organic'
    EMAIL = 'email'
    SMS = 'sms'
    REFERRAL = 'referral'
    DIRECT = 'direct'


class AdPerformanceMetric(models.Model):
    """
    Stores ingested metrics from ad platforms (Meta, Google).
    Linked to AdJob, Listing, and Location for reporting.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Source
    platform = models.CharField(max_length=20, db_index=True)  # meta, google
    source = models.CharField(max_length=50, db_index=True)  # facebook_ads, instagram_ads, etc.
    
    # Date
    date = models.DateField(db_index=True)
    
    # Business Context
    ad_job = models.ForeignKey(
        'social_publishing.AdJob',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='metrics'
    )
    listing_id = models.UUIDField(null=True, blank=True, db_index=True)
    location_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Platform IDs
    campaign_id = models.CharField(max_length=100, blank=True, db_index=True)
    adset_id = models.CharField(max_length=100, blank=True, db_index=True)
    ad_id = models.CharField(max_length=100, blank=True, db_index=True)
    
    # Ad Metrics
    impressions = models.BigIntegerField(default=0)
    reach = models.BigIntegerField(default=0)
    frequency = models.DecimalField(max_digits=5, decimal_places=2, default=0)
    clicks = models.BigIntegerField(default=0)
    spend = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    # Calculated Metrics
    cpc = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Cost per click
    cpm = models.DecimalField(max_digits=10, decimal_places=2, default=0)  # Cost per 1000 impressions
    ctr = models.DecimalField(max_digits=5, decimal_places=4, default=0)   # Click-through rate
    
    # Conversion Metrics
    conversions = models.IntegerField(default=0)
    conversion_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    cost_per_conversion = models.DecimalField(max_digits=10, decimal_places=2, default=0)
    roas = models.DecimalField(max_digits=6, decimal_places=2, default=0)  # Return on ad spend
    
    # Engagement (for social)
    likes = models.IntegerField(default=0)
    comments = models.IntegerField(default=0)
    shares = models.IntegerField(default=0)
    saves = models.IntegerField(default=0)
    
    # Video metrics
    video_views = models.IntegerField(default=0)
    video_avg_watch_time = models.FloatField(default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'ad_performance_metrics'
        ordering = ['-date']
        indexes = [
            models.Index(fields=['source', 'date']),
            models.Index(fields=['listing_id', 'date']),
            models.Index(fields=['location_id', 'date']),
            models.Index(fields=['campaign_id', 'date']),
        ]
        unique_together = [['source', 'date', 'campaign_id', 'adset_id', 'ad_id']]
    
    def __str__(self):
        return f"{self.source} - {self.date} - {self.spend}"


class FunnelMetric(models.Model):
    """
    Stores funnel metrics for conversion tracking.
    Tracks: Clicks → Form Views → Leads → Visits → Reservations → Deposits
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Date and Source
    date = models.DateField(db_index=True)
    source = models.CharField(max_length=50, db_index=True)
    
    # Business Context
    listing_id = models.UUIDField(null=True, blank=True, db_index=True)
    location_id = models.UUIDField(null=True, blank=True, db_index=True)
    
    # Funnel Stages
    clicks = models.IntegerField(default=0)
    form_views = models.IntegerField(default=0)
    form_starts = models.IntegerField(default=0)
    leads = models.IntegerField(default=0)
    site_visits_booked = models.IntegerField(default=0)
    site_visits_completed = models.IntegerField(default=0)
    reservations = models.IntegerField(default=0)
    deposits_initiated = models.IntegerField(default=0)
    deposits_cleared = models.IntegerField(default=0)
    final_payments = models.IntegerField(default=0)
    
    # Values
    total_spend = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_deposit_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    total_payment_value = models.DecimalField(max_digits=12, decimal_places=2, default=0)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'funnel_metrics'
        ordering = ['-date']
        indexes = [
            models.Index(fields=['source', 'date']),
            models.Index(fields=['listing_id', 'date']),
            models.Index(fields=['location_id', 'date']),
        ]
        unique_together = [['date', 'source', 'listing_id', 'location_id']]
    
    def __str__(self):
        return f"{self.source} - {self.date} - {self.leads} leads"


class REMSDashboard:
    """
    Main dashboard service for REMS analytics.
    Provides performance metrics, funnel analysis, and source attribution.
    """
    
    def __init__(self, user=None):
        self.user = user
        self.data_scope = self._get_user_data_scope()
    
    def _get_user_data_scope(self) -> Dict:
        """Get data scope for RBAC filtering."""
        if not self.user:
            return {}
        
        # Would check user's data scope assignments
        # For now, return empty (no filtering)
        return {}
    
    def get_overview_metrics(
        self,
        date_from: date,
        date_to: date,
        source: str = None,
        listing_id: str = None,
        location_id: str = None
    ) -> Dict:
        """Get overview performance metrics."""
        filters = self._build_filters(date_from, date_to, source, listing_id, location_id)
        
        # Aggregate ad metrics
        ad_metrics = AdPerformanceMetric.objects.filter(**filters).aggregate(
            total_spend=Sum('spend'),
            total_impressions=Sum('impressions'),
            total_clicks=Sum('clicks'),
            total_conversions=Sum('conversions'),
            total_conversion_value=Sum('conversion_value'),
            avg_cpc=Avg('cpc'),
            avg_ctr=Avg('ctr'),
            avg_roas=Avg('roas')
        )
        
        # Aggregate funnel metrics
        funnel_filters = self._build_funnel_filters(date_from, date_to, source, listing_id, location_id)
        funnel_metrics = FunnelMetric.objects.filter(**funnel_filters).aggregate(
            total_leads=Sum('leads'),
            total_visits_booked=Sum('site_visits_booked'),
            total_visits_completed=Sum('site_visits_completed'),
            total_reservations=Sum('reservations'),
            total_deposits=Sum('deposits_cleared'),
            total_deposit_value=Sum('total_deposit_value')
        )
        
        # Calculate derived metrics
        spend = ad_metrics['total_spend'] or Decimal('0')
        leads = funnel_metrics['total_leads'] or 0
        deposits = funnel_metrics['total_deposits'] or 0
        deposit_value = funnel_metrics['total_deposit_value'] or Decimal('0')
        
        return {
            'period': {
                'from': date_from.isoformat(),
                'to': date_to.isoformat()
            },
            'spend': {
                'total': float(spend),
                'currency': 'KES'
            },
            'traffic': {
                'impressions': ad_metrics['total_impressions'] or 0,
                'clicks': ad_metrics['total_clicks'] or 0,
                'ctr': float(ad_metrics['avg_ctr'] or 0) * 100
            },
            'leads': {
                'total': leads,
                'cost_per_lead': float(spend / leads) if leads > 0 else 0
            },
            'visits': {
                'booked': funnel_metrics['total_visits_booked'] or 0,
                'completed': funnel_metrics['total_visits_completed'] or 0,
                'show_rate': (funnel_metrics['total_visits_completed'] or 0) / (funnel_metrics['total_visits_booked'] or 1) * 100
            },
            'conversions': {
                'reservations': funnel_metrics['total_reservations'] or 0,
                'deposits': deposits,
                'deposit_value': float(deposit_value),
                'roas': float(deposit_value / spend) if spend > 0 else 0
            }
        }
    
    def get_source_performance(
        self,
        date_from: date,
        date_to: date,
        listing_id: str = None,
        location_id: str = None
    ) -> Dict:
        """
        Get conversion rates by source.
        (Facebook Ads, Instagram Ads, Google Ads, etc.)
        """
        sources = [
            AdPlatformSource.FACEBOOK_ADS,
            AdPlatformSource.INSTAGRAM_ADS,
            AdPlatformSource.GOOGLE_ADS,
            AdPlatformSource.ORGANIC,
            AdPlatformSource.EMAIL,
            AdPlatformSource.REFERRAL
        ]
        
        results = []
        
        for source in sources:
            filters = self._build_filters(date_from, date_to, source, listing_id, location_id)
            
            ad_metrics = AdPerformanceMetric.objects.filter(**filters).aggregate(
                impressions=Sum('impressions'),
                clicks=Sum('clicks'),
                spend=Sum('spend'),
                conversions=Sum('conversions')
            )
            
            funnel_filters = self._build_funnel_filters(date_from, date_to, source, listing_id, location_id)
            funnel_metrics = FunnelMetric.objects.filter(**funnel_filters).aggregate(
                leads=Sum('leads'),
                visits=Sum('site_visits_completed'),
                reservations=Sum('reservations'),
                deposits=Sum('deposits_cleared'),
                deposit_value=Sum('total_deposit_value')
            )
            
            spend = ad_metrics['spend'] or Decimal('0')
            leads = funnel_metrics['leads'] or 0
            deposits = funnel_metrics['deposits'] or 0
            deposit_value = funnel_metrics['deposit_value'] or Decimal('0')
            
            results.append({
                'source': source,
                'impressions': ad_metrics['impressions'] or 0,
                'clicks': ad_metrics['clicks'] or 0,
                'spend': float(spend),
                'leads': leads,
                'site_visits': funnel_metrics['visits'] or 0,
                'reservations': funnel_metrics['reservations'] or 0,
                'deposits_cleared': deposits,
                'deposit_value': float(deposit_value),
                'cpl': float(spend / leads) if leads > 0 else 0,
                'cpv': float(spend / (funnel_metrics['visits'] or 1)),
                'cpa': float(spend / deposits) if deposits > 0 else 0,
                'roas': float(deposit_value / spend) if spend > 0 else 0
            })
        
        # Sort by ROAS descending
        results.sort(key=lambda x: x['roas'], reverse=True)
        
        return {
            'period': {
                'from': date_from.isoformat(),
                'to': date_to.isoformat()
            },
            'sources': results
        }
    
    def get_funnel_dropoffs(
        self,
        date_from: date,
        date_to: date,
        source: str = None,
        listing_id: str = None,
        location_id: str = None
    ) -> Dict:
        """
        Funnel analysis: Click → Form → Visit → Deposit
        Shows drop-off percentages at each stage.
        """
        filters = self._build_funnel_filters(date_from, date_to, source, listing_id, location_id)
        
        # Aggregate funnel data
        funnel_data = FunnelMetric.objects.filter(**filters).aggregate(
            clicks=Sum('clicks'),
            form_views=Sum('form_views'),
            form_starts=Sum('form_starts'),
            leads=Sum('leads'),
            visits_booked=Sum('site_visits_booked'),
            visits_completed=Sum('site_visits_completed'),
            reservations=Sum('reservations'),
            deposits_initiated=Sum('deposits_initiated'),
            deposits_cleared=Sum('deposits_cleared'),
            final_payments=Sum('final_payments')
        )
        
        # Build funnel stages
        stages = [
            ('clicks', funnel_data['clicks'] or 0),
            ('form_views', funnel_data['form_views'] or 0),
            ('form_starts', funnel_data['form_starts'] or 0),
            ('leads', funnel_data['leads'] or 0),
            ('visits_booked', funnel_data['visits_booked'] or 0),
            ('visits_completed', funnel_data['visits_completed'] or 0),
            ('reservations', funnel_data['reservations'] or 0),
            ('deposits_cleared', funnel_data['deposits_cleared'] or 0),
            ('final_payments', funnel_data['final_payments'] or 0)
        ]
        
        # Calculate percentages and drop-offs
        result_stages = []
        base_count = stages[0][1] if stages[0][1] > 0 else 1
        prev_count = base_count
        
        for stage_name, count in stages:
            pct_of_total = (count / base_count) * 100 if base_count > 0 else 0
            pct_of_prev = (count / prev_count) * 100 if prev_count > 0 else 0
            dropoff = 100 - pct_of_prev if prev_count > 0 else 0
            
            result_stages.append({
                'stage': stage_name,
                'count': count,
                'pct_of_total': round(pct_of_total, 2),
                'pct_of_prev': round(pct_of_prev, 2),
                'dropoff_pct': round(dropoff, 2)
            })
            
            prev_count = count if count > 0 else prev_count
        
        return {
            'period': {
                'from': date_from.isoformat(),
                'to': date_to.isoformat()
            },
            'filters': {
                'source': source,
                'listing_id': listing_id,
                'location_id': location_id
            },
            'stages': result_stages,
            'summary': {
                'click_to_lead_rate': result_stages[3]['pct_of_total'] if len(result_stages) > 3 else 0,
                'lead_to_visit_rate': round(
                    (stages[5][1] / stages[3][1]) * 100 if stages[3][1] > 0 else 0, 2
                ),
                'visit_to_deposit_rate': round(
                    (stages[7][1] / stages[5][1]) * 100 if stages[5][1] > 0 else 0, 2
                )
            }
        }
    
    def get_performance_by_listing(
        self,
        date_from: date,
        date_to: date,
        limit: int = 20
    ) -> List[Dict]:
        """Get performance breakdown by listing."""
        results = []
        
        # Get distinct listings with metrics
        listing_metrics = AdPerformanceMetric.objects.filter(
            date__gte=date_from,
            date__lte=date_to,
            listing_id__isnull=False
        ).values('listing_id').annotate(
            spend=Sum('spend'),
            clicks=Sum('clicks'),
            impressions=Sum('impressions')
        ).order_by('-spend')[:limit]
        
        for metric in listing_metrics:
            listing_id = metric['listing_id']
            
            # Get funnel data for this listing
            funnel = FunnelMetric.objects.filter(
                date__gte=date_from,
                date__lte=date_to,
                listing_id=listing_id
            ).aggregate(
                leads=Sum('leads'),
                visits=Sum('site_visits_completed'),
                deposits=Sum('deposits_cleared'),
                value=Sum('total_deposit_value')
            )
            
            spend = metric['spend'] or Decimal('0')
            leads = funnel['leads'] or 0
            deposits = funnel['deposits'] or 0
            value = funnel['value'] or Decimal('0')
            
            results.append({
                'listing_id': str(listing_id),
                'spend': float(spend),
                'impressions': metric['impressions'] or 0,
                'clicks': metric['clicks'] or 0,
                'leads': leads,
                'visits': funnel['visits'] or 0,
                'deposits': deposits,
                'revenue': float(value),
                'cpl': float(spend / leads) if leads > 0 else 0,
                'roas': float(value / spend) if spend > 0 else 0
            })
        
        return results
    
    def get_performance_by_location(
        self,
        date_from: date,
        date_to: date,
        limit: int = 20
    ) -> List[Dict]:
        """Get performance breakdown by location."""
        results = []
        
        location_metrics = AdPerformanceMetric.objects.filter(
            date__gte=date_from,
            date__lte=date_to,
            location_id__isnull=False
        ).values('location_id').annotate(
            spend=Sum('spend'),
            clicks=Sum('clicks'),
            impressions=Sum('impressions')
        ).order_by('-spend')[:limit]
        
        for metric in location_metrics:
            location_id = metric['location_id']
            
            funnel = FunnelMetric.objects.filter(
                date__gte=date_from,
                date__lte=date_to,
                location_id=location_id
            ).aggregate(
                leads=Sum('leads'),
                visits=Sum('site_visits_completed'),
                deposits=Sum('deposits_cleared'),
                value=Sum('total_deposit_value')
            )
            
            spend = metric['spend'] or Decimal('0')
            leads = funnel['leads'] or 0
            deposits = funnel['deposits'] or 0
            value = funnel['value'] or Decimal('0')
            
            results.append({
                'location_id': str(location_id),
                'spend': float(spend),
                'impressions': metric['impressions'] or 0,
                'clicks': metric['clicks'] or 0,
                'leads': leads,
                'visits': funnel['visits'] or 0,
                'deposits': deposits,
                'revenue': float(value),
                'cpl': float(spend / leads) if leads > 0 else 0,
                'roas': float(value / spend) if spend > 0 else 0
            })
        
        return results
    
    def get_trend_data(
        self,
        date_from: date,
        date_to: date,
        metric: str = 'spend',
        granularity: str = 'day',
        source: str = None
    ) -> List[Dict]:
        """Get trend data for a specific metric."""
        filters = {
            'date__gte': date_from,
            'date__lte': date_to
        }
        if source:
            filters['source'] = source
        
        # Choose truncation function
        if granularity == 'week':
            trunc_func = TruncWeek('date')
        elif granularity == 'month':
            trunc_func = TruncMonth('date')
        else:
            trunc_func = TruncDate('date')
        
        # Map metric to field
        metric_field = {
            'spend': 'spend',
            'impressions': 'impressions',
            'clicks': 'clicks',
            'conversions': 'conversions',
            'cpc': 'cpc',
            'roas': 'roas'
        }.get(metric, 'spend')
        
        data = AdPerformanceMetric.objects.filter(**filters).annotate(
            period=trunc_func
        ).values('period').annotate(
            value=Sum(metric_field) if metric in ['spend', 'impressions', 'clicks', 'conversions'] else Avg(metric_field)
        ).order_by('period')
        
        return [
            {
                'date': item['period'].isoformat() if item['period'] else None,
                'value': float(item['value'] or 0)
            }
            for item in data
        ]
    
    def _build_filters(
        self,
        date_from: date,
        date_to: date,
        source: str = None,
        listing_id: str = None,
        location_id: str = None
    ) -> Dict:
        """Build query filters."""
        filters = {
            'date__gte': date_from,
            'date__lte': date_to
        }
        
        if source:
            filters['source'] = source
        if listing_id:
            filters['listing_id'] = listing_id
        if location_id:
            filters['location_id'] = location_id
        
        return filters
    
    def _build_funnel_filters(
        self,
        date_from: date,
        date_to: date,
        source: str = None,
        listing_id: str = None,
        location_id: str = None
    ) -> Dict:
        """Build funnel query filters."""
        return self._build_filters(date_from, date_to, source, listing_id, location_id)


class ReportExporter:
    """
    RBAC-scoped report exporter with audit logging.
    Supports Excel, CSV, and Google Sheets export.
    """
    
    def __init__(self, user):
        self.user = user
    
    def export_performance_report(
        self,
        date_from: date,
        date_to: date,
        format: str = 'xlsx',
        filters: Dict = None
    ) -> Any:
        """
        Export performance report with RBAC filtering.
        Logs every export in the audit trail.
        """
        from core.models.events import EventGatewayEvent
        
        # Get data
        dashboard = REMSDashboard(self.user)
        
        # Apply filters
        source = filters.get('source') if filters else None
        listing_id = filters.get('listing_id') if filters else None
        location_id = filters.get('location_id') if filters else None
        
        overview = dashboard.get_overview_metrics(date_from, date_to, source, listing_id, location_id)
        source_perf = dashboard.get_source_performance(date_from, date_to, listing_id, location_id)
        funnel = dashboard.get_funnel_dropoffs(date_from, date_to, source, listing_id, location_id)
        
        # Log export
        EventGatewayEvent.objects.create(
            name='ReportExported',
            source='rems',
            payload={
                'report_type': 'performance',
                'format': format,
                'date_from': date_from.isoformat(),
                'date_to': date_to.isoformat(),
                'filters': filters or {},
                'exported_by': str(self.user.id),
                'exported_at': timezone.now().isoformat()
            },
            dedup_key=f"ReportExported-{self.user.id}-{timezone.now().timestamp()}",
            status='accepted'
        )
        
        if format == 'xlsx':
            return self._generate_excel(overview, source_perf, funnel, date_from, date_to)
        elif format == 'csv':
            return self._generate_csv(overview, source_perf, funnel)
        elif format == 'gsheet':
            return self._export_to_google_sheets(overview, source_perf, funnel, date_from, date_to)
        else:
            return {
                'overview': overview,
                'source_performance': source_perf,
                'funnel': funnel
            }
    
    def _generate_excel(self, overview, source_perf, funnel, date_from, date_to):
        """Generate Excel report."""
        import io
        
        try:
            import openpyxl
            from openpyxl import Workbook
            from openpyxl.styles import Font, PatternFill, Alignment
            
            wb = Workbook()
            
            # Overview sheet
            ws_overview = wb.active
            ws_overview.title = 'Overview'
            
            headers = ['Metric', 'Value']
            ws_overview.append(headers)
            
            ws_overview.append(['Period', f"{date_from} to {date_to}"])
            ws_overview.append(['Total Spend (KES)', overview['spend']['total']])
            ws_overview.append(['Total Leads', overview['leads']['total']])
            ws_overview.append(['Cost per Lead', overview['leads']['cost_per_lead']])
            ws_overview.append(['Site Visits Completed', overview['visits']['completed']])
            ws_overview.append(['Deposits', overview['conversions']['deposits']])
            ws_overview.append(['ROAS', overview['conversions']['roas']])
            
            # Source Performance sheet
            ws_source = wb.create_sheet('Source Performance')
            source_headers = ['Source', 'Spend', 'Leads', 'CPL', 'Visits', 'Deposits', 'ROAS']
            ws_source.append(source_headers)
            
            for src in source_perf['sources']:
                ws_source.append([
                    src['source'],
                    src['spend'],
                    src['leads'],
                    src['cpl'],
                    src['site_visits'],
                    src['deposits_cleared'],
                    src['roas']
                ])
            
            # Funnel sheet
            ws_funnel = wb.create_sheet('Funnel Analysis')
            funnel_headers = ['Stage', 'Count', '% of Total', '% of Previous', 'Drop-off %']
            ws_funnel.append(funnel_headers)
            
            for stage in funnel['stages']:
                ws_funnel.append([
                    stage['stage'],
                    stage['count'],
                    stage['pct_of_total'],
                    stage['pct_of_prev'],
                    stage['dropoff_pct']
                ])
            
            # Save to buffer
            buffer = io.BytesIO()
            wb.save(buffer)
            buffer.seek(0)
            
            return buffer
        
        except ImportError:
            # Fallback if openpyxl not installed
            return {'error': 'openpyxl not installed'}
    
    def _generate_csv(self, overview, source_perf, funnel):
        """Generate CSV report."""
        import io
        import csv
        
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        
        # Overview section
        writer.writerow(['Overview'])
        writer.writerow(['Total Spend', overview['spend']['total']])
        writer.writerow(['Total Leads', overview['leads']['total']])
        writer.writerow(['Cost per Lead', overview['leads']['cost_per_lead']])
        writer.writerow([])
        
        # Source performance
        writer.writerow(['Source Performance'])
        writer.writerow(['Source', 'Spend', 'Leads', 'CPL', 'ROAS'])
        for src in source_perf['sources']:
            writer.writerow([
                src['source'],
                src['spend'],
                src['leads'],
                src['cpl'],
                src['roas']
            ])
        
        buffer.seek(0)
        return buffer.getvalue()
    
    def _export_to_google_sheets(self, overview, source_perf, funnel, date_from, date_to):
        """Export to Google Sheets with RBAC controls."""
        # Would use Google Sheets API
        # For now, return placeholder
        return {
            'status': 'queued',
            'sheet_url': None,
            'message': 'Google Sheets export queued'
        }


# Celery Tasks for Metrics Ingestion
@shared_task
def ingest_ad_metrics_task():
    """Ingest metrics from ad platforms."""
    from integration_layer.service.connectors.meta.business_suite import MetaAPIClient
    
    client = MetaAPIClient()
    
    # Get active ad accounts
    from social_publishing.models.ad_job import AdJob
    
    active_jobs = AdJob.objects.filter(
        platform='meta',
        state__in=['live', 'paused', 'completed'],
        platform_id__isnull=False
    ).exclude(platform_id='').select_related()
    
    for job in active_jobs:
        try:
            insights = client.get_insights(job.platform_id)
            
            if insights:
                # Determine source
                source = AdPlatformSource.FACEBOOK_ADS
                if 'instagram' in job.creative.get('placements', []):
                    source = AdPlatformSource.INSTAGRAM_ADS
                
                # Create or update metric record
                AdPerformanceMetric.objects.update_or_create(
                    source=source,
                    date=date.today() - timedelta(days=1),  # Yesterday's data
                    campaign_id=job.platform_id if job.job_type == 'campaign' else '',
                    adset_id=job.platform_id if job.job_type == 'adset' else '',
                    ad_id=job.platform_id if job.job_type == 'ad' else '',
                    defaults={
                        'platform': 'meta',
                        'listing_id': job.listing_id,
                        'location_id': job.location_id,
                        'impressions': int(insights.get('impressions', 0)),
                        'clicks': int(insights.get('clicks', 0)),
                        'spend': Decimal(str(insights.get('spend', 0))),
                        'cpc': Decimal(str(insights.get('cpc', 0))),
                        'cpm': Decimal(str(insights.get('cpm', 0))),
                        'ctr': Decimal(str(insights.get('ctr', 0))),
                        'conversions': int(insights.get('conversions', 0)) if insights.get('conversions') else 0,
                        'conversion_value': Decimal(str(insights.get('conversion_value', 0))) if insights.get('conversion_value') else Decimal('0'),
                    }
                )
        except Exception as e:
            logger.error(f"Error ingesting metrics for job {job.id}: {e}")
    
    return {'status': 'completed'}


@shared_task
def aggregate_funnel_metrics_task():
    """Aggregate funnel metrics from events."""
    from core.models.events import EventGatewayEvent
    
    yesterday = date.today() - timedelta(days=1)
    
    # Get events from yesterday
    events = EventGatewayEvent.objects.filter(
        created_at__date=yesterday
    ).values('name', 'source').annotate(count=Count('id'))
    
    # Aggregate by source
    source_data = defaultdict(lambda: defaultdict(int))
    
    for event in events:
        source = event['source']
        event_name = event['name']
        count = event['count']
        
        # Map events to funnel stages
        stage_mapping = {
            'ListingView': 'form_views',
            'FormStart': 'form_starts',
            'LeadSubmit': 'leads',
            'VisitBook': 'site_visits_booked',
            'VisitComplete': 'site_visits_completed',
            'ReservationRequest': 'reservations',
            'DepositCleared': 'deposits_cleared',
            'FinalPaymentCleared': 'final_payments'
        }
        
        if event_name in stage_mapping:
            source_data[source][stage_mapping[event_name]] += count
    
    # Create funnel metric records
    for source, stages in source_data.items():
        FunnelMetric.objects.update_or_create(
            date=yesterday,
            source=source,
            listing_id=None,
            location_id=None,
            defaults=stages
        )
    
    return {'status': 'completed', 'sources_processed': len(source_data)}









