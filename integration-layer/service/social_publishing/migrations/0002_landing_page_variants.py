# Generated migration for Landing Page Variants and enhanced Ad/Social Jobs
# LandingPageVariant, AdJob enhancements, SocialJob enhancements

from django.db import migrations, models
import django.db.models.deletion
import django.contrib.postgres.fields
import uuid


class Migration(migrations.Migration):
    
    dependencies = [
        ('social_publishing', '0001_initial'),
    ]
    
    operations = [
        # LandingPageVariant Model - Campaign-specific landing pages
        migrations.CreateModel(
            name='LandingPageVariant',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('listing_id', models.UUIDField(db_index=True)),
                ('canonical_url', models.URLField(max_length=500)),
                ('variant_url', models.URLField(max_length=2000)),
                ('variant_slug', models.SlugField(max_length=100)),
                
                # UTM Parameters
                ('utm_source', models.CharField(max_length=50)),
                ('utm_medium', models.CharField(max_length=50)),
                ('utm_campaign', models.CharField(max_length=255)),
                ('utm_content', models.CharField(blank=True, max_length=255)),
                ('utm_term', models.CharField(blank=True, max_length=255)),
                
                # Platform Click ID Templates
                ('gclid_template', models.CharField(default='{gclid}', max_length=100)),
                ('fbclid_template', models.CharField(default='{fbclid}', max_length=100)),
                ('ttclid_template', models.CharField(blank=True, max_length=100)),
                ('li_fat_id_template', models.CharField(blank=True, max_length=100)),
                
                # Full tracking template
                ('tracking_template', models.JSONField(default=dict)),
                
                # Meta
                ('is_active', models.BooleanField(default=True)),
                ('page_views', models.IntegerField(default=0)),
                ('conversions', models.IntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'landing_page_variants',
                'ordering': ['-created_at'],
                'unique_together': {('listing_id', 'utm_source', 'utm_medium', 'utm_campaign')},
                'indexes': [
                    models.Index(fields=['listing_id'], name='idx_lpv_listing'),
                    models.Index(fields=['utm_source', 'utm_campaign'], name='idx_lpv_source_campaign'),
                    models.Index(fields=['variant_slug'], name='idx_lpv_slug'),
                ],
            },
        ),
        
        # Add landing_page_variant FK to AdJob
        migrations.AddField(
            model_name='adjob',
            name='landing_page_variant',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='ad_jobs', to='social_publishing.landingpagevariant'),
        ),
        
        # Add locked destination URL to AdJob
        migrations.AddField(
            model_name='adjob',
            name='destination_url_locked',
            field=models.URLField(blank=True, max_length=2000, help_text='Locked destination URL, cannot be changed without approval'),
        ),
        
        # Add performance metrics to AdJob
        migrations.AddField(
            model_name='adjob',
            name='impressions',
            field=models.BigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='adjob',
            name='clicks',
            field=models.BigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='adjob',
            name='conversions',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='adjob',
            name='conversion_value',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=15),
        ),
        migrations.AddField(
            model_name='adjob',
            name='spend',
            field=models.DecimalField(decimal_places=2, default=0, max_digits=12),
        ),
        migrations.AddField(
            model_name='adjob',
            name='last_metrics_sync',
            field=models.DateTimeField(blank=True, null=True),
        ),
        
        # Add drift detection fields to AdJob
        migrations.AddField(
            model_name='adjob',
            name='platform_checksum',
            field=models.CharField(blank=True, max_length=64, help_text='SHA256 of platform state for drift detection'),
        ),
        migrations.AddField(
            model_name='adjob',
            name='local_checksum',
            field=models.CharField(blank=True, max_length=64, help_text='SHA256 of local state for drift detection'),
        ),
        migrations.AddField(
            model_name='adjob',
            name='last_drift_check',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='adjob',
            name='has_drift',
            field=models.BooleanField(default=False, db_index=True),
        ),
        migrations.AddField(
            model_name='adjob',
            name='drift_fields',
            field=django.contrib.postgres.fields.ArrayField(base_field=models.CharField(max_length=100), blank=True, default=list, size=None),
        ),
        
        # Add webhook tracking
        migrations.AddField(
            model_name='adjob',
            name='last_webhook_event',
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name='adjob',
            name='webhook_event_count',
            field=models.IntegerField(default=0),
        ),
        
        # Add similar fields to SocialJob
        migrations.AddField(
            model_name='socialjob',
            name='landing_page_variant',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='social_jobs', to='social_publishing.landingpagevariant'),
        ),
        migrations.AddField(
            model_name='socialjob',
            name='destination_url',
            field=models.URLField(blank=True, max_length=2000),
        ),
        migrations.AddField(
            model_name='socialjob',
            name='impressions',
            field=models.BigIntegerField(default=0),
        ),
        migrations.AddField(
            model_name='socialjob',
            name='engagements',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='socialjob',
            name='link_clicks',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='socialjob',
            name='shares',
            field=models.IntegerField(default=0),
        ),
        migrations.AddField(
            model_name='socialjob',
            name='last_metrics_sync',
            field=models.DateTimeField(blank=True, null=True),
        ),
        
        # OAuthConnection Model - Admin-controlled OAuth connections
        migrations.CreateModel(
            name='OAuthConnection',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('provider', models.CharField(choices=[
                    ('meta', 'Meta (Facebook/Instagram)'),
                    ('google', 'Google Ads'),
                    ('linkedin', 'LinkedIn'),
                    ('tiktok', 'TikTok'),
                ], max_length=20, db_index=True)),
                ('account_id', models.CharField(max_length=100, db_index=True)),
                ('account_name', models.CharField(max_length=255)),
                ('account_type', models.CharField(choices=[
                    ('ad_account', 'Ad Account'),
                    ('page', 'Page'),
                    ('profile', 'Profile'),
                ], max_length=20)),
                ('access_token_encrypted', models.BinaryField()),
                ('refresh_token_encrypted', models.BinaryField(blank=True, null=True)),
                ('token_expires_at', models.DateTimeField()),
                ('scopes', django.contrib.postgres.fields.ArrayField(
                    base_field=models.CharField(max_length=100), default=list, size=None
                )),
                ('is_active', models.BooleanField(default=True, db_index=True)),
                ('last_used_at', models.DateTimeField(blank=True, null=True)),
                ('last_token_refresh', models.DateTimeField(blank=True, null=True)),
                ('token_refresh_count', models.IntegerField(default=0)),
                
                # RBAC - Only Admin 1/2 can connect/rotate
                ('connected_by', models.UUIDField(db_index=True)),
                ('connected_at', models.DateTimeField(auto_now_add=True)),
                ('last_rotated_by', models.UUIDField(blank=True, null=True)),
                ('last_rotated_at', models.DateTimeField(blank=True, null=True)),
                
                # Health monitoring
                ('health_status', models.CharField(choices=[
                    ('healthy', 'Healthy'),
                    ('warning', 'Warning'),
                    ('error', 'Error'),
                    ('expired', 'Expired'),
                ], default='healthy', max_length=20)),
                ('last_health_check', models.DateTimeField(blank=True, null=True)),
                ('error_message', models.TextField(blank=True)),
                ('consecutive_failures', models.IntegerField(default=0)),
            ],
            options={
                'db_table': 'oauth_connections',
                'ordering': ['-connected_at'],
                'unique_together': {('provider', 'account_id')},
                'indexes': [
                    models.Index(fields=['provider', 'is_active'], name='idx_oauth_provider_active'),
                    models.Index(fields=['health_status'], name='idx_oauth_health'),
                ],
            },
        ),
        
        # OAuthConnectionAudit Model - Audit trail for OAuth operations
        migrations.CreateModel(
            name='OAuthConnectionAudit',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('connection', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='audit_logs', to='social_publishing.oauthconnection')),
                ('action', models.CharField(choices=[
                    ('connected', 'Connected'),
                    ('disconnected', 'Disconnected'),
                    ('token_refreshed', 'Token Refreshed'),
                    ('token_rotated', 'Token Rotated'),
                    ('permissions_changed', 'Permissions Changed'),
                    ('health_check_failed', 'Health Check Failed'),
                    ('health_restored', 'Health Restored'),
                ], max_length=30)),
                ('performed_by', models.UUIDField()),
                ('performed_at', models.DateTimeField(auto_now_add=True)),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True)),
                ('user_agent', models.TextField(blank=True)),
                ('details', models.JSONField(default=dict)),
                ('step_up_verified', models.BooleanField(default=False, help_text='True if MFA was required and verified')),
            ],
            options={
                'db_table': 'oauth_connection_audits',
                'ordering': ['-performed_at'],
            },
        ),
    ]









