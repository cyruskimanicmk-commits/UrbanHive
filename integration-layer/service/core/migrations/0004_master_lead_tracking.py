# Generated migration for Marketing Acquisition models
# MasterLead, LeadTouchpoint, LeadSegment, EventGatewayEvent enhancements

from django.db import migrations, models
import django.db.models.deletion
import uuid

# Conditionally import PostgreSQL fields - use JSONField for SQLite compatibility
try:
    from django.contrib.postgres.fields import ArrayField
except ImportError:
    # Fallback for SQLite - use JSONField instead
    ArrayField = None


class Migration(migrations.Migration):
    
    dependencies = [
        ('core', '0003_event_gateway_event'),
    ]
    
    operations = [
        # MasterLead Model - Single source of truth for leads
        migrations.CreateModel(
            name='MasterLead',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('email', models.EmailField(blank=True, db_index=True, max_length=255, null=True)),
                ('phone', models.CharField(blank=True, db_index=True, max_length=50, null=True)),
                ('national_id_hash', models.CharField(blank=True, db_index=True, max_length=64, null=True, help_text='SHA256 hash of national ID')),
                ('first_name', models.CharField(blank=True, max_length=100)),
                ('last_name', models.CharField(blank=True, max_length=100)),
                
                # Deduplication
                ('dedup_key_email', models.CharField(blank=True, db_index=True, max_length=64, null=True, help_text='SHA256 of normalized email')),
                ('dedup_key_phone', models.CharField(blank=True, db_index=True, max_length=64, null=True, help_text='SHA256 of normalized phone')),
                ('canonical_lead', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='duplicates', to='core.masterlead', help_text='Points to the canonical lead if this is a duplicate')),
                ('is_canonical', models.BooleanField(default=True, db_index=True)),
                
                # First Touch Attribution
                ('first_touch_source', models.CharField(blank=True, db_index=True, max_length=50)),
                ('first_touch_medium', models.CharField(blank=True, max_length=50)),
                ('first_touch_campaign', models.CharField(blank=True, max_length=255)),
                ('first_touch_ad_set', models.CharField(blank=True, max_length=255)),
                ('first_touch_ad', models.CharField(blank=True, max_length=255)),
                ('first_touch_creative', models.CharField(blank=True, max_length=255)),
                ('first_touch_placement', models.CharField(blank=True, max_length=100)),
                ('first_touch_gclid', models.CharField(blank=True, db_index=True, max_length=255)),
                ('first_touch_fbclid', models.CharField(blank=True, db_index=True, max_length=255)),
                ('first_touch_at', models.DateTimeField(blank=True, null=True)),
                
                # Last Touch Attribution  
                ('last_touch_source', models.CharField(blank=True, max_length=50)),
                ('last_touch_medium', models.CharField(blank=True, max_length=50)),
                ('last_touch_campaign', models.CharField(blank=True, max_length=255)),
                ('last_touch_at', models.DateTimeField(blank=True, null=True)),
                
                # Status and Consent
                ('status', models.CharField(choices=[
                    ('new', 'New'),
                    ('contacted', 'Contacted'),
                    ('qualified', 'Qualified'),
                    ('site_visit_scheduled', 'Site Visit Scheduled'),
                    ('site_visit_completed', 'Site Visit Completed'),
                    ('negotiating', 'Negotiating'),
                    ('converted', 'Converted'),
                    ('lost', 'Lost'),
                    ('nurture', 'Nurture'),
                ], default='new', db_index=True, max_length=30)),
                ('nurture_segment', models.CharField(blank=True, max_length=50)),
                
                # Consent Management
                ('consent_marketing', models.BooleanField(default=False)),
                ('consent_email', models.BooleanField(default=False)),
                ('consent_sms', models.BooleanField(default=False)),
                ('consent_whatsapp', models.BooleanField(default=False)),
                ('consent_analytics', models.BooleanField(default=False)),
                ('consent_updated_at', models.DateTimeField(blank=True, null=True)),
                ('consent_ip', models.GenericIPAddressField(blank=True, null=True)),
                ('suppressed', models.BooleanField(default=False, db_index=True)),
                ('suppression_reason', models.CharField(blank=True, max_length=100)),
                
                # Engagement Scoring
                ('engagement_score', models.IntegerField(default=0)),
                ('last_engagement_at', models.DateTimeField(blank=True, null=True)),
                ('total_page_views', models.IntegerField(default=0)),
                ('total_listing_views', models.IntegerField(default=0)),
                ('total_form_submissions', models.IntegerField(default=0)),
                
                # CRM Integration
                ('crm_id', models.CharField(blank=True, db_index=True, max_length=255, null=True)),
                ('crm_provider', models.CharField(blank=True, max_length=50)),
                ('crm_sync_status', models.CharField(choices=[
                    ('pending', 'Pending'),
                    ('synced', 'Synced'),
                    ('failed', 'Failed'),
                    ('conflict', 'Conflict'),
                ], default='pending', max_length=20)),
                ('crm_synced_at', models.DateTimeField(blank=True, null=True)),
                ('hubspot_id', models.CharField(blank=True, db_index=True, max_length=255, null=True)),
                ('zoho_id', models.CharField(blank=True, db_index=True, max_length=255, null=True)),
                
                # Listing Interest
                ('interested_listings', ArrayField(
                    base_field=models.UUIDField(), blank=True, default=list, size=None
                ) if ArrayField else models.JSONField(blank=True, default=list)),
                ('interested_locations', ArrayField(
                    base_field=models.UUIDField(), blank=True, default=list, size=None
                ) if ArrayField else models.JSONField(blank=True, default=list)),
                ('budget_min', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)),
                ('budget_max', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)),
                
                # Browser/Device Identifiers
                ('client_ids', ArrayField(
                    base_field=models.CharField(max_length=100), blank=True, default=list, size=None
                ) if ArrayField else models.JSONField(blank=True, default=list)),
                ('fbp', models.CharField(blank=True, max_length=255, help_text='Facebook browser pixel identifier')),
                ('fbc', models.CharField(blank=True, max_length=255, help_text='Facebook click identifier from cookie')),
                
                # Metadata
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
                ('assigned_to', models.UUIDField(blank=True, null=True, db_index=True)),
            ],
            options={
                'db_table': 'master_leads',
                'ordering': ['-created_at'],
                'indexes': [
                    models.Index(fields=['email', 'phone'], name='idx_masterlead_email_phone'),
                    models.Index(fields=['status', 'assigned_to'], name='idx_masterlead_status_owner'),
                    models.Index(fields=['first_touch_source', 'first_touch_campaign'], name='idx_masterlead_attribution'),
                    models.Index(fields=['created_at'], name='idx_masterlead_created'),
                    models.Index(fields=['engagement_score'], name='idx_masterlead_engagement'),
                    models.Index(fields=['crm_sync_status'], name='idx_masterlead_crm_sync'),
                ],
            },
        ),
        
        # LeadTouchpoint Model - Records each interaction
        migrations.CreateModel(
            name='LeadTouchpoint',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('lead', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='touchpoints', to='core.masterlead')),
                ('touchpoint_type', models.CharField(choices=[
                    ('page_view', 'Page View'),
                    ('listing_view', 'Listing View'),
                    ('form_start', 'Form Started'),
                    ('form_submit', 'Form Submitted'),
                    ('email_open', 'Email Opened'),
                    ('email_click', 'Email Clicked'),
                    ('sms_click', 'SMS Link Clicked'),
                    ('whatsapp_click', 'WhatsApp Clicked'),
                    ('call_request', 'Call Requested'),
                    ('site_visit', 'Site Visit'),
                    ('ad_click', 'Ad Clicked'),
                    ('ad_impression', 'Ad Impression'),
                ], max_length=30)),
                ('channel', models.CharField(max_length=50)),
                ('source', models.CharField(blank=True, max_length=50)),
                ('medium', models.CharField(blank=True, max_length=50)),
                ('campaign', models.CharField(blank=True, max_length=255)),
                ('ad_set', models.CharField(blank=True, max_length=255)),
                ('ad', models.CharField(blank=True, max_length=255)),
                ('creative', models.CharField(blank=True, max_length=255)),
                ('placement', models.CharField(blank=True, max_length=100)),
                ('gclid', models.CharField(blank=True, max_length=255)),
                ('fbclid', models.CharField(blank=True, max_length=255)),
                ('listing_id', models.UUIDField(blank=True, null=True, db_index=True)),
                ('location_id', models.UUIDField(blank=True, null=True)),
                ('page_url', models.URLField(blank=True, max_length=2000)),
                ('referrer_url', models.URLField(blank=True, max_length=2000)),
                ('session_id', models.CharField(blank=True, max_length=100)),
                ('client_id', models.CharField(blank=True, max_length=100)),
                ('user_agent', models.TextField(blank=True)),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True)),
                ('engagement_value', models.IntegerField(default=1, help_text='Points added to engagement score')),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
            ],
            options={
                'db_table': 'lead_touchpoints',
                'ordering': ['-created_at'],
                'indexes': [
                    models.Index(fields=['lead', 'created_at'], name='idx_touchpoint_lead_time'),
                    models.Index(fields=['touchpoint_type', 'channel'], name='idx_touchpoint_type_channel'),
                    models.Index(fields=['listing_id'], name='idx_touchpoint_listing'),
                ],
            },
        ),
        
        # LeadSegment Model - Nurture segment definitions
        migrations.CreateModel(
            name='LeadSegment',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=100, unique=True)),
                ('description', models.TextField(blank=True)),
                ('segment_type', models.CharField(choices=[
                    ('static', 'Static'),
                    ('dynamic', 'Dynamic'),
                ], default='dynamic', max_length=20)),
                ('filter_criteria', models.JSONField(default=dict, help_text='JSON criteria for dynamic segments')),
                ('is_active', models.BooleanField(default=True)),
                ('sync_to_meta', models.BooleanField(default=False)),
                ('sync_to_google', models.BooleanField(default=False)),
                ('meta_audience_id', models.CharField(blank=True, max_length=100)),
                ('google_audience_id', models.CharField(blank=True, max_length=100)),
                ('last_synced_at', models.DateTimeField(blank=True, null=True)),
                ('member_count', models.IntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'lead_segments',
                'ordering': ['name'],
            },
        ),
        
        # LeadSegmentMembership
        migrations.CreateModel(
            name='LeadSegmentMembership',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('lead', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='segment_memberships', to='core.masterlead')),
                ('segment', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='memberships', to='core.leadsegment')),
                ('added_at', models.DateTimeField(auto_now_add=True)),
                ('removed_at', models.DateTimeField(blank=True, null=True)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={
                'db_table': 'lead_segment_memberships',
                'unique_together': {('lead', 'segment')},
            },
        ),
        
        # AdPerformanceMetric Model - For reporting dashboard
        migrations.CreateModel(
            name='AdPerformanceMetric',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('date', models.DateField(db_index=True)),
                ('platform', models.CharField(choices=[
                    ('meta', 'Meta'),
                    ('google', 'Google'),
                    ('linkedin', 'LinkedIn'),
                    ('tiktok', 'TikTok'),
                ], max_length=20, db_index=True)),
                ('account_id', models.CharField(max_length=100)),
                ('campaign_id', models.CharField(blank=True, db_index=True, max_length=100)),
                ('campaign_name', models.CharField(blank=True, max_length=255)),
                ('ad_set_id', models.CharField(blank=True, max_length=100)),
                ('ad_set_name', models.CharField(blank=True, max_length=255)),
                ('ad_id', models.CharField(blank=True, max_length=100)),
                ('ad_name', models.CharField(blank=True, max_length=255)),
                ('listing_id', models.UUIDField(blank=True, null=True, db_index=True)),
                ('location_id', models.UUIDField(blank=True, null=True, db_index=True)),
                ('impressions', models.BigIntegerField(default=0)),
                ('clicks', models.BigIntegerField(default=0)),
                ('spend', models.DecimalField(decimal_places=2, default=0, max_digits=12)),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('conversions', models.IntegerField(default=0)),
                ('conversion_value', models.DecimalField(decimal_places=2, default=0, max_digits=15)),
                ('reach', models.BigIntegerField(default=0)),
                ('frequency', models.DecimalField(decimal_places=2, default=0, max_digits=8)),
                ('cpc', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('cpm', models.DecimalField(decimal_places=2, default=0, max_digits=10)),
                ('ctr', models.DecimalField(decimal_places=4, default=0, max_digits=8)),
                ('raw_data', models.JSONField(blank=True, default=dict)),
                ('ingested_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'ad_performance_metrics',
                'ordering': ['-date'],
                'unique_together': {('date', 'platform', 'ad_id')},
                'indexes': [
                    models.Index(fields=['date', 'platform'], name='idx_admetric_date_platform'),
                    models.Index(fields=['campaign_id'], name='idx_admetric_campaign'),
                    models.Index(fields=['listing_id', 'date'], name='idx_admetric_listing_date'),
                    models.Index(fields=['location_id', 'date'], name='idx_admetric_location_date'),
                ],
            },
        ),
        
        # FunnelMetric Model - For conversion funnel analysis
        migrations.CreateModel(
            name='FunnelMetric',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('date', models.DateField(db_index=True)),
                ('listing_id', models.UUIDField(blank=True, null=True, db_index=True)),
                ('location_id', models.UUIDField(blank=True, null=True, db_index=True)),
                ('source', models.CharField(blank=True, db_index=True, max_length=50)),
                ('medium', models.CharField(blank=True, max_length=50)),
                ('campaign', models.CharField(blank=True, max_length=255)),
                ('ad_clicks', models.IntegerField(default=0)),
                ('page_views', models.IntegerField(default=0)),
                ('listing_views', models.IntegerField(default=0)),
                ('form_starts', models.IntegerField(default=0)),
                ('form_completions', models.IntegerField(default=0)),
                ('leads_generated', models.IntegerField(default=0)),
                ('site_visits_booked', models.IntegerField(default=0)),
                ('site_visits_completed', models.IntegerField(default=0)),
                ('reservations', models.IntegerField(default=0)),
                ('deposits_cleared', models.IntegerField(default=0)),
                ('final_payments_cleared', models.IntegerField(default=0)),
                ('transfers_completed', models.IntegerField(default=0)),
                ('total_revenue', models.DecimalField(decimal_places=2, default=0, max_digits=15)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'funnel_metrics',
                'ordering': ['-date'],
                'unique_together': {('date', 'listing_id', 'location_id', 'source', 'medium', 'campaign')},
                'indexes': [
                    models.Index(fields=['date', 'source'], name='idx_funnel_date_source'),
                    models.Index(fields=['listing_id', 'date'], name='idx_funnel_listing_date'),
                ],
            },
        ),
        
        # DriftEvent Model - For Meta/Google drift detection
        migrations.CreateModel(
            name='DriftEvent',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('platform', models.CharField(max_length=20)),
                ('object_type', models.CharField(max_length=30)),
                ('object_id', models.CharField(max_length=100, db_index=True)),
                ('local_state', models.JSONField()),
                ('remote_state', models.JSONField()),
                ('drift_fields', ArrayField(
                    base_field=models.CharField(max_length=100), default=list, size=None
                ) if ArrayField else models.JSONField(default=list)),
                ('severity', models.CharField(choices=[
                    ('info', 'Info'),
                    ('warning', 'Warning'),
                    ('critical', 'Critical'),
                ], default='warning', max_length=20)),
                ('status', models.CharField(choices=[
                    ('pending', 'Pending Review'),
                    ('accepted', 'Accepted'),
                    ('resolved', 'Resolved'),
                    ('ignored', 'Ignored'),
                ], default='pending', max_length=20, db_index=True)),
                ('resolution_action', models.CharField(blank=True, max_length=50)),
                ('resolution_notes', models.TextField(blank=True)),
                ('resolved_by', models.UUIDField(blank=True, null=True)),
                ('resolved_at', models.DateTimeField(blank=True, null=True)),
                ('detected_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'drift_events',
                'ordering': ['-detected_at'],
                'indexes': [
                    models.Index(fields=['platform', 'object_type', 'status'], name='idx_drift_platform_status'),
                    models.Index(fields=['detected_at'], name='idx_drift_detected'),
                ],
            },
        ),
        
        # Enhance EventGatewayEvent with additional fields
        migrations.AddField(
            model_name='eventgatewayevent',
            name='campaign_id',
            field=models.CharField(blank=True, db_index=True, max_length=100),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='ad_set_id',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='ad_id',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='creative_id',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='placement',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='event_source_url',
            field=models.URLField(blank=True, max_length=2000),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='client_user_agent',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='client_ip',
            field=models.GenericIPAddressField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='afms_verified',
            field=models.BooleanField(default=False, help_text='True if conversion verified by AFMS'),
        ),
        migrations.AddField(
            model_name='eventgatewayevent',
            name='afms_verification_id',
            field=models.CharField(blank=True, max_length=100),
        ),
    ]







