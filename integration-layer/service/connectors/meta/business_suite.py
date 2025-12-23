"""
Meta Business Suite Connector.

Implements webhook subscriptions, reconciliation sync, and drift detection
to keep REMS aligned with changes in Meta Business Suite.

Subscribes to relevant webhooks for ad account and page events.
Runs scheduled reconciliation sync comparing remote state to local state.
Flags differences for review with audit notes.
"""
import uuid
import hashlib
import json
import hmac
from typing import Optional, Dict, List, Any
from datetime import datetime, timedelta
from decimal import Decimal

from django.conf import settings
from django.db import models, transaction
from django.utils import timezone

from celery import shared_task
from celery.schedules import crontab
import requests
import logging

logger = logging.getLogger(__name__)


class MetaAPIClient:
    """
    Low-level Meta Graph API client.
    """
    
    def __init__(self):
        self.api_version = getattr(settings, 'META_API_VERSION', 'v18.0')
        self.base_url = f"https://graph.facebook.com/{self.api_version}"
        self.access_token = self._get_access_token()
    
    def _get_access_token(self) -> str:
        """Get current access token from OAuth store."""
        from core.models.oauth import OAuthToken
        
        try:
            token = OAuthToken.objects.filter(
                provider='meta',
                is_active=True
            ).order_by('-updated_at').first()
            
            if token and not token.is_expired:
                return token.access_token
        except Exception as e:
            logger.error(f"Error fetching Meta access token: {e}")
        
        return getattr(settings, 'META_ACCESS_TOKEN', '')
    
    def get(self, endpoint: str, params: Dict = None) -> Dict:
        """Make GET request to Meta API."""
        params = params or {}
        params['access_token'] = self.access_token
        
        response = requests.get(
            f"{self.base_url}/{endpoint}",
            params=params,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    
    def post(self, endpoint: str, data: Dict = None) -> Dict:
        """Make POST request to Meta API."""
        data = data or {}
        data['access_token'] = self.access_token
        
        response = requests.post(
            f"{self.base_url}/{endpoint}",
            json=data,
            timeout=30
        )
        response.raise_for_status()
        return response.json()
    
    # Campaign Management
    def get_campaigns(self, ad_account_id: str, fields: List[str] = None) -> List[Dict]:
        """Get campaigns for an ad account."""
        fields = fields or [
            'id', 'name', 'status', 'objective', 'daily_budget',
            'lifetime_budget', 'start_time', 'stop_time', 'created_time',
            'updated_time'
        ]
        
        result = self.get(
            f"act_{ad_account_id}/campaigns",
            params={'fields': ','.join(fields), 'limit': 100}
        )
        
        campaigns = result.get('data', [])
        
        # Handle pagination
        while result.get('paging', {}).get('next'):
            response = requests.get(result['paging']['next'], timeout=30)
            result = response.json()
            campaigns.extend(result.get('data', []))
        
        return campaigns
    
    def get_adsets(self, campaign_id: str, fields: List[str] = None) -> List[Dict]:
        """Get ad sets for a campaign."""
        fields = fields or [
            'id', 'name', 'status', 'daily_budget', 'lifetime_budget',
            'targeting', 'bid_amount', 'billing_event', 'optimization_goal',
            'start_time', 'end_time', 'created_time', 'updated_time'
        ]
        
        result = self.get(
            f"{campaign_id}/adsets",
            params={'fields': ','.join(fields), 'limit': 100}
        )
        return result.get('data', [])
    
    def get_ads(self, adset_id: str, fields: List[str] = None) -> List[Dict]:
        """Get ads for an ad set."""
        fields = fields or [
            'id', 'name', 'status', 'creative', 'tracking_specs',
            'created_time', 'updated_time'
        ]
        
        result = self.get(
            f"{adset_id}/ads",
            params={'fields': ','.join(fields), 'limit': 100}
        )
        return result.get('data', [])
    
    def get_insights(
        self,
        object_id: str,
        date_preset: str = 'yesterday',
        fields: List[str] = None
    ) -> Dict:
        """Get insights for an ad object."""
        fields = fields or [
            'impressions', 'clicks', 'spend', 'cpc', 'cpm', 'ctr',
            'reach', 'frequency', 'conversions', 'conversion_values',
            'actions', 'cost_per_action_type'
        ]
        
        result = self.get(
            f"{object_id}/insights",
            params={
                'fields': ','.join(fields),
                'date_preset': date_preset
            }
        )
        
        data = result.get('data', [])
        return data[0] if data else {}
    
    # Campaign Creation
    def create_campaign(
        self,
        ad_account_id: str,
        name: str,
        objective: str,
        status: str = 'PAUSED',
        special_ad_categories: List[str] = None
    ) -> Dict:
        """Create a new campaign."""
        data = {
            'name': name,
            'objective': objective,
            'status': status,
            'special_ad_categories': special_ad_categories or ['HOUSING']
        }
        
        return self.post(f"act_{ad_account_id}/campaigns", data)
    
    def create_adset(
        self,
        campaign_id: str,
        name: str,
        targeting: Dict,
        daily_budget: int = None,
        lifetime_budget: int = None,
        optimization_goal: str = 'LEAD_GENERATION',
        billing_event: str = 'IMPRESSIONS',
        start_time: datetime = None,
        end_time: datetime = None
    ) -> Dict:
        """Create a new ad set."""
        # Get ad account from campaign
        campaign = self.get(campaign_id, params={'fields': 'account_id'})
        account_id = campaign.get('account_id')
        
        data = {
            'name': name,
            'campaign_id': campaign_id,
            'targeting': targeting,
            'optimization_goal': optimization_goal,
            'billing_event': billing_event,
            'status': 'PAUSED'
        }
        
        if daily_budget:
            data['daily_budget'] = daily_budget
        if lifetime_budget:
            data['lifetime_budget'] = lifetime_budget
        if start_time:
            data['start_time'] = start_time.isoformat()
        if end_time:
            data['end_time'] = end_time.isoformat()
        
        return self.post(f"act_{account_id}/adsets", data)
    
    def create_ad(
        self,
        adset_id: str,
        name: str,
        creative_id: str,
        status: str = 'PAUSED',
        tracking_specs: Dict = None
    ) -> Dict:
        """Create a new ad."""
        # Get ad account from adset
        adset = self.get(adset_id, params={'fields': 'account_id'})
        account_id = adset.get('account_id')
        
        data = {
            'name': name,
            'adset_id': adset_id,
            'creative': {'creative_id': creative_id},
            'status': status
        }
        
        if tracking_specs:
            data['tracking_specs'] = tracking_specs
        
        return self.post(f"act_{account_id}/ads", data)


class DriftEvent(models.Model):
    """
    Records drift between REMS and Meta Business Suite.
    Flagged for review when changes made in Meta don't match local state.
    """
    
    DRIFT_TYPE_CHOICES = [
        ('modified', 'Object Modified in Meta'),
        ('orphaned', 'Object Exists in Meta but not REMS'),
        ('missing', 'Object Exists in REMS but not Meta'),
        ('status_mismatch', 'Status Mismatch'),
        ('budget_mismatch', 'Budget Mismatch'),
        ('targeting_mismatch', 'Targeting Mismatch'),
    ]
    
    RESOLUTION_STATUS_CHOICES = [
        ('pending', 'Pending Review'),
        ('accepted', 'Accepted (Update REMS)'),
        ('rejected', 'Rejected (Revert Meta)'),
        ('ignored', 'Ignored'),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Related AdJob (if exists)
    ad_job = models.ForeignKey(
        'social_publishing.AdJob',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='drift_events'
    )
    
    # Platform reference
    platform = models.CharField(max_length=20, default='meta')
    platform_id = models.CharField(max_length=100, db_index=True)
    object_type = models.CharField(max_length=20)  # campaign, adset, ad
    object_name = models.CharField(max_length=255, blank=True)
    
    # Drift details
    drift_type = models.CharField(max_length=30, choices=DRIFT_TYPE_CHOICES)
    local_state = models.JSONField(default=dict, blank=True)
    remote_state = models.JSONField(default=dict, blank=True)
    differences = models.JSONField(default=dict, blank=True)
    
    # Checksums
    local_checksum = models.CharField(max_length=64, blank=True)
    remote_checksum = models.CharField(max_length=64, blank=True)
    
    # Flags
    is_orphaned = models.BooleanField(default=False)
    requires_review = models.BooleanField(default=True)
    
    # Resolution
    resolution_status = models.CharField(
        max_length=20,
        choices=RESOLUTION_STATUS_CHOICES,
        default='pending'
    )
    resolved_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='resolved_drift_events'
    )
    resolved_at = models.DateTimeField(null=True, blank=True)
    resolution_notes = models.TextField(blank=True)
    
    # Audit
    audit_note = models.TextField(blank=True)
    detected_at = models.DateTimeField(default=timezone.now)
    
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = 'meta_drift_events'
        ordering = ['-detected_at']
        indexes = [
            models.Index(fields=['platform_id', 'drift_type']),
            models.Index(fields=['requires_review', 'resolution_status']),
        ]
    
    def __str__(self):
        return f"{self.drift_type} - {self.platform_id}"
    
    @classmethod
    def compute_checksum(cls, state: Dict) -> str:
        """Compute checksum for state comparison."""
        payload = json.dumps(state, sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()
    
    @classmethod
    def detect_differences(cls, local: Dict, remote: Dict) -> Dict:
        """Detect differences between local and remote state."""
        differences = {}
        
        # Compare each field
        all_keys = set(local.keys()) | set(remote.keys())
        
        for key in all_keys:
            local_val = local.get(key)
            remote_val = remote.get(key)
            
            if local_val != remote_val:
                differences[key] = {
                    'local': local_val,
                    'remote': remote_val
                }
        
        return differences


class MetaWebhookHandler:
    """
    Handles incoming webhooks from Meta Business Suite.
    Subscribes to ad account and page events.
    """
    
    SUBSCRIBED_EVENTS = {
        'ad_account': [
            'campaigns',
            'adsets',
            'ads',
            'ad_creatives',
        ],
        'page': [
            'leadgen',
            'messages',
            'messaging_postbacks',
        ]
    }
    
    @classmethod
    def verify_signature(cls, payload: bytes, signature: str) -> bool:
        """Verify webhook signature from Meta."""
        app_secret = getattr(settings, 'META_APP_SECRET', '')
        
        if not app_secret:
            logger.warning("META_APP_SECRET not configured, skipping signature verification")
            return True
        
        expected_signature = hmac.new(
            app_secret.encode('utf-8'),
            payload,
            hashlib.sha256
        ).hexdigest()
        
        return hmac.compare_digest(f"sha256={expected_signature}", signature)
    
    @classmethod
    def handle_webhook(cls, payload: Dict) -> Dict:
        """Process incoming webhook from Meta."""
        object_type = payload.get('object')
        entries = payload.get('entry', [])
        
        results = []
        
        for entry in entries:
            entry_id = entry.get('id')
            changes = entry.get('changes', [])
            
            for change in changes:
                field = change.get('field')
                value = change.get('value', {})
                
                result = cls._process_change(object_type, entry_id, field, value)
                results.append(result)
        
        return {'processed': len(results), 'results': results}
    
    @classmethod
    def _process_change(
        cls,
        object_type: str,
        entry_id: str,
        field: str,
        value: Dict
    ) -> Dict:
        """Process a single change from webhook."""
        from social_publishing.models.ad_job import AdJob
        
        # Determine the type of change
        if field in ['campaigns', 'adsets', 'ads']:
            # Ad object change
            action = value.get('action')
            object_id = value.get('id')
            
            # Find local AdJob
            ad_job = AdJob.objects.filter(
                platform='meta',
                platform_id=object_id
            ).first()
            
            if action in ['update', 'create']:
                # Check for drift
                if ad_job:
                    cls._check_drift(ad_job, value)
                else:
                    # Orphaned object - exists in Meta but not REMS
                    DriftEvent.objects.create(
                        platform='meta',
                        platform_id=object_id,
                        object_type=field.rstrip('s'),  # campaigns -> campaign
                        object_name=value.get('name', ''),
                        drift_type='orphaned',
                        remote_state=value,
                        is_orphaned=True,
                        requires_review=True,
                        audit_note=f"Object created/updated in Meta but not found in REMS"
                    )
            
            return {
                'field': field,
                'action': action,
                'object_id': object_id,
                'ad_job_found': ad_job is not None
            }
        
        elif field == 'leadgen':
            # Lead form submission
            leadgen_id = value.get('leadgen_id')
            form_id = value.get('form_id')
            page_id = value.get('page_id')
            ad_id = value.get('ad_id')
            
            # Queue lead processing
            process_meta_lead.delay(leadgen_id, form_id, page_id, ad_id)
            
            return {
                'field': 'leadgen',
                'leadgen_id': leadgen_id,
                'queued': True
            }
        
        return {'field': field, 'processed': False}
    
    @classmethod
    def _check_drift(cls, ad_job, remote_state: Dict):
        """Check if local state differs from remote state."""
        local_state = {
            'name': ad_job.name,
            'status': ad_job.platform_status,
            'daily_budget': str(ad_job.daily_budget) if ad_job.daily_budget else None,
            'lifetime_budget': str(ad_job.lifetime_budget) if ad_job.lifetime_budget else None,
        }
        
        local_checksum = DriftEvent.compute_checksum(local_state)
        remote_checksum = DriftEvent.compute_checksum({
            'name': remote_state.get('name'),
            'status': remote_state.get('status'),
            'daily_budget': remote_state.get('daily_budget'),
            'lifetime_budget': remote_state.get('lifetime_budget'),
        })
        
        if local_checksum != remote_checksum:
            differences = DriftEvent.detect_differences(local_state, remote_state)
            
            # Determine drift type
            drift_type = 'modified'
            if 'status' in differences:
                drift_type = 'status_mismatch'
            elif 'daily_budget' in differences or 'lifetime_budget' in differences:
                drift_type = 'budget_mismatch'
            
            DriftEvent.objects.create(
                ad_job=ad_job,
                platform='meta',
                platform_id=ad_job.platform_id,
                object_type=ad_job.job_type,
                object_name=ad_job.name,
                drift_type=drift_type,
                local_state=local_state,
                remote_state=remote_state,
                differences=differences,
                local_checksum=local_checksum,
                remote_checksum=remote_checksum,
                requires_review=True,
                audit_note=f"Change detected in Meta Business Suite"
            )
            
            # Mark ad job as having drift
            ad_job.has_drift = True
            ad_job.drift_detected_at = timezone.now()
            ad_job.drift_details = differences
            ad_job.save(update_fields=['has_drift', 'drift_detected_at', 'drift_details', 'updated_at'])


class MetaReconciliationSync:
    """
    Scheduled reconciliation sync that compares remote state to local state.
    Runs every 15 minutes and flags differences for review.
    """
    
    def __init__(self):
        self.client = MetaAPIClient()
    
    def reconcile_all(self):
        """Reconcile all active ad accounts."""
        from social_publishing.models.ad_job import AdJob
        
        # Get distinct ad accounts with active jobs
        active_accounts = AdJob.objects.filter(
            platform='meta',
            state__in=['live', 'paused', 'scheduled']
        ).values_list('account_id', flat=True).distinct()
        
        results = []
        for account_id in active_accounts:
            if account_id:
                result = self.reconcile_account(account_id)
                results.append(result)
        
        return results
    
    def reconcile_account(self, account_id: str) -> Dict:
        """Reconcile a single ad account."""
        from social_publishing.models.ad_job import AdJob
        
        result = {
            'account_id': account_id,
            'campaigns_checked': 0,
            'adsets_checked': 0,
            'ads_checked': 0,
            'drift_events_created': 0,
            'errors': []
        }
        
        try:
            # Fetch all campaigns from Meta
            remote_campaigns = self.client.get_campaigns(account_id)
            
            for remote in remote_campaigns:
                result['campaigns_checked'] += 1
                
                # Find local campaign
                local = AdJob.objects.filter(
                    platform='meta',
                    platform_id=remote['id'],
                    job_type='campaign'
                ).first()
                
                if not local:
                    # Orphaned campaign
                    DriftEvent.objects.create(
                        platform='meta',
                        platform_id=remote['id'],
                        object_type='campaign',
                        object_name=remote.get('name', ''),
                        drift_type='orphaned',
                        remote_state=remote,
                        is_orphaned=True,
                        requires_review=True,
                        audit_note=f"Campaign exists in Meta but not in REMS"
                    )
                    result['drift_events_created'] += 1
                    continue
                
                # Check for drift
                drift_detected = self._check_campaign_drift(local, remote)
                if drift_detected:
                    result['drift_events_created'] += 1
                
                # Reconcile ad sets
                try:
                    remote_adsets = self.client.get_adsets(remote['id'])
                    for remote_adset in remote_adsets:
                        result['adsets_checked'] += 1
                        
                        local_adset = AdJob.objects.filter(
                            platform='meta',
                            platform_id=remote_adset['id'],
                            job_type='adset'
                        ).first()
                        
                        if not local_adset:
                            DriftEvent.objects.create(
                                platform='meta',
                                platform_id=remote_adset['id'],
                                object_type='adset',
                                object_name=remote_adset.get('name', ''),
                                drift_type='orphaned',
                                remote_state=remote_adset,
                                is_orphaned=True,
                                requires_review=True,
                                audit_note=f"Ad set exists in Meta but not in REMS"
                            )
                            result['drift_events_created'] += 1
                            continue
                        
                        drift_detected = self._check_adset_drift(local_adset, remote_adset)
                        if drift_detected:
                            result['drift_events_created'] += 1
                except Exception as e:
                    result['errors'].append(f"Error fetching adsets for {remote['id']}: {e}")
        
        except Exception as e:
            result['errors'].append(f"Error reconciling account {account_id}: {e}")
        
        return result
    
    def _check_campaign_drift(self, local, remote: Dict) -> bool:
        """Check campaign for drift."""
        local_state = {
            'name': local.name,
            'status': local.platform_status or local.state,
            'objective': local.objective,
            'daily_budget': str(local.daily_budget) if local.daily_budget else None,
            'lifetime_budget': str(local.lifetime_budget) if local.lifetime_budget else None,
        }
        
        remote_normalized = {
            'name': remote.get('name'),
            'status': remote.get('status'),
            'objective': remote.get('objective'),
            'daily_budget': str(remote.get('daily_budget')) if remote.get('daily_budget') else None,
            'lifetime_budget': str(remote.get('lifetime_budget')) if remote.get('lifetime_budget') else None,
        }
        
        local_checksum = DriftEvent.compute_checksum(local_state)
        remote_checksum = DriftEvent.compute_checksum(remote_normalized)
        
        if local_checksum != remote_checksum:
            differences = DriftEvent.detect_differences(local_state, remote_normalized)
            
            DriftEvent.objects.create(
                ad_job=local,
                platform='meta',
                platform_id=remote['id'],
                object_type='campaign',
                object_name=remote.get('name', ''),
                drift_type='modified',
                local_state=local_state,
                remote_state=remote_normalized,
                differences=differences,
                local_checksum=local_checksum,
                remote_checksum=remote_checksum,
                requires_review=True,
                audit_note=f"Campaign '{remote.get('name')}' state differs between REMS and Meta"
            )
            
            local.has_drift = True
            local.drift_detected_at = timezone.now()
            local.drift_details = differences
            local.save(update_fields=['has_drift', 'drift_detected_at', 'drift_details', 'updated_at'])
            
            return True
        
        return False
    
    def _check_adset_drift(self, local, remote: Dict) -> bool:
        """Check ad set for drift."""
        local_state = {
            'name': local.name,
            'status': local.platform_status or local.state,
            'daily_budget': str(local.daily_budget) if local.daily_budget else None,
            'targeting': local.targeting,
        }
        
        remote_normalized = {
            'name': remote.get('name'),
            'status': remote.get('status'),
            'daily_budget': str(remote.get('daily_budget')) if remote.get('daily_budget') else None,
            'targeting': remote.get('targeting', {}),
        }
        
        local_checksum = DriftEvent.compute_checksum(local_state)
        remote_checksum = DriftEvent.compute_checksum(remote_normalized)
        
        if local_checksum != remote_checksum:
            differences = DriftEvent.detect_differences(local_state, remote_normalized)
            
            DriftEvent.objects.create(
                ad_job=local,
                platform='meta',
                platform_id=remote['id'],
                object_type='adset',
                object_name=remote.get('name', ''),
                drift_type='modified',
                local_state=local_state,
                remote_state=remote_normalized,
                differences=differences,
                local_checksum=local_checksum,
                remote_checksum=remote_checksum,
                requires_review=True,
                audit_note=f"Ad set '{remote.get('name')}' state differs between REMS and Meta"
            )
            
            local.has_drift = True
            local.drift_detected_at = timezone.now()
            local.drift_details = differences
            local.save(update_fields=['has_drift', 'drift_detected_at', 'drift_details', 'updated_at'])
            
            return True
        
        return False


# Celery Tasks
@shared_task
def reconcile_meta_accounts():
    """Scheduled reconciliation sync - runs every 15 minutes."""
    sync = MetaReconciliationSync()
    results = sync.reconcile_all()
    
    total_drift = sum(r.get('drift_events_created', 0) for r in results)
    logger.info(f"Meta reconciliation complete. Drift events created: {total_drift}")
    
    return {
        'accounts_processed': len(results),
        'total_drift_events': total_drift,
        'results': results
    }


@shared_task
def sync_meta_insights():
    """Hourly sync of Meta Ads insights into REMS dashboards."""
    from social_publishing.models.ad_job import AdJob
    
    client = MetaAPIClient()
    
    active_jobs = AdJob.objects.filter(
        platform='meta',
        state__in=['live', 'paused', 'completed'],
        platform_id__isnull=False
    ).exclude(platform_id='')
    
    synced = 0
    errors = []
    
    for job in active_jobs:
        try:
            insights = client.get_insights(job.platform_id)
            
            if insights:
                job.impressions = int(insights.get('impressions', 0))
                job.clicks = int(insights.get('clicks', 0))
                job.spend = Decimal(str(insights.get('spend', 0)))
                job.conversions = int(insights.get('conversions', 0)) if insights.get('conversions') else 0
                job.conversion_value = Decimal(str(insights.get('conversion_value', 0))) if insights.get('conversion_value') else Decimal('0')
                job.last_metrics_sync = timezone.now()
                job.save(update_fields=[
                    'impressions', 'clicks', 'spend', 'conversions',
                    'conversion_value', 'last_metrics_sync', 'updated_at'
                ])
                synced += 1
        except Exception as e:
            errors.append(f"Error syncing {job.id}: {e}")
    
    logger.info(f"Meta insights sync complete. Synced: {synced}, Errors: {len(errors)}")
    
    return {
        'synced': synced,
        'errors': errors
    }


@shared_task
def process_meta_lead(leadgen_id: str, form_id: str, page_id: str, ad_id: str = None):
    """Process a lead from Meta Lead Gen Form."""
    from core.models.master_lead import MasterLead, LeadSource
    
    client = MetaAPIClient()
    
    try:
        # Fetch lead data from Meta
        lead_data = client.get(
            leadgen_id,
            params={'fields': 'field_data,created_time,ad_id,form_id,page_id'}
        )
        
        # Parse field data
        field_data = {}
        for field in lead_data.get('field_data', []):
            field_data[field['name']] = field['values'][0] if field.get('values') else ''
        
        # Get ad details for attribution
        campaign_id = None
        adset_id = None
        if ad_id:
            try:
                ad_details = client.get(
                    ad_id,
                    params={'fields': 'campaign_id,adset_id'}
                )
                campaign_id = ad_details.get('campaign_id')
                adset_id = ad_details.get('adset_id')
            except:
                pass
        
        # Create/deduplicate lead
        lead, created = MasterLead.deduplicate_and_get_or_create(
            phone=field_data.get('phone_number'),
            email=field_data.get('email'),
            first_name=field_data.get('first_name', ''),
            last_name=field_data.get('last_name', ''),
            first_touch_source=LeadSource.FACEBOOK_ADS,
            first_touch_medium='cpc',
            first_touch_campaign=campaign_id or '',
            marketing_consent=True,  # Implied by form submission
        )
        
        # Store Meta-specific data
        lead.custom_fields.update({
            'meta_leadgen_id': leadgen_id,
            'meta_form_id': form_id,
            'meta_page_id': page_id,
            'meta_ad_id': ad_id,
            'meta_campaign_id': campaign_id,
            'meta_adset_id': adset_id,
        })
        lead.save(update_fields=['custom_fields', 'updated_at'])
        
        # Emit lead event
        from core.services.unified_events import EventGateway, StandardEventNames
        
        gateway = EventGateway()
        gateway.track_event(
            event_name=StandardEventNames.LEAD_SUBMIT,
            source='meta_leadgen',
            lead_id=str(lead.id),
            user_data={
                'email': lead.email,
                'phone': lead.phone,
                'first_name': lead.first_name,
                'last_name': lead.last_name,
            },
            custom_data={
                'form_id': form_id,
                'page_id': page_id,
                'ad_id': ad_id,
            }
        )
        
        logger.info(f"Meta lead processed: {lead.id} (created={created})")
        
        return {
            'lead_id': str(lead.id),
            'created': created
        }
    
    except Exception as e:
        logger.error(f"Error processing Meta lead {leadgen_id}: {e}")
        raise


# Celery Beat Schedule (add to celery config)
CELERY_BEAT_SCHEDULE_META = {
    'reconcile-meta-accounts': {
        'task': 'connectors.meta.business_suite.reconcile_meta_accounts',
        'schedule': crontab(minute='*/15'),  # Every 15 minutes
    },
    'sync-meta-insights': {
        'task': 'connectors.meta.business_suite.sync_meta_insights',
        'schedule': crontab(minute=0),  # Every hour
    },
}









