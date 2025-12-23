# Generated migration for SEO and AI Copilot models
# LocationPage, SEOContentCalendar, AIActionLog, AIApprovalRequest

from django.db import migrations, models
import django.db.models.deletion
import django.contrib.postgres.fields
import uuid


class Migration(migrations.Migration):
    
    dependencies = [
        ('core', '0003_seed_kenya_locations'),
    ]
    
    operations = [
        # LocationPage Model - SEO pages for counties/sub-counties
        migrations.CreateModel(
            name='LocationPage',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('location', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='seo_page', to='core.kenyalocation')),
                ('slug', models.SlugField(max_length=200, unique=True)),
                ('canonical_url', models.URLField(max_length=500)),
                ('meta_title', models.CharField(max_length=70)),
                ('meta_description', models.CharField(max_length=160)),
                ('h1_heading', models.CharField(max_length=100)),
                ('introduction', models.TextField()),
                ('key_features', models.JSONField(default=list)),
                ('market_insights', models.TextField(blank=True)),
                ('schema_markup', models.JSONField(default=dict)),
                ('internal_links', models.JSONField(default=list, help_text='Links to related location pages')),
                ('listing_count', models.IntegerField(default=0)),
                ('avg_price', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)),
                ('min_price', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)),
                ('max_price', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)),
                ('is_published', models.BooleanField(default=False, db_index=True)),
                ('published_at', models.DateTimeField(blank=True, null=True)),
                ('last_content_update', models.DateTimeField(blank=True, null=True)),
                ('stats_updated_at', models.DateTimeField(blank=True, null=True)),
                ('page_views', models.IntegerField(default=0)),
                ('leads_generated', models.IntegerField(default=0)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'seo_location_pages',
                'ordering': ['location__name'],
                'indexes': [
                    models.Index(fields=['slug'], name='idx_locpage_slug'),
                    models.Index(fields=['is_published'], name='idx_locpage_published'),
                ],
            },
        ),
        
        # SEOContentCalendar Model - Content planning and execution
        migrations.CreateModel(
            name='SEOContentCalendar',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=200)),
                ('content_type', models.CharField(choices=[
                    ('listing_promo', 'Listing Promotion'),
                    ('location_feature', 'Location Feature'),
                    ('market_update', 'Market Update'),
                    ('seasonal', 'Seasonal Campaign'),
                    ('testimonial', 'Testimonial'),
                    ('blog_post', 'Blog Post'),
                ], max_length=30)),
                ('listing_id', models.UUIDField(blank=True, null=True, db_index=True)),
                ('location_id', models.UUIDField(blank=True, null=True, db_index=True)),
                ('target_platforms', django.contrib.postgres.fields.ArrayField(
                    base_field=models.CharField(max_length=30), default=list, size=None
                )),
                ('scheduled_date', models.DateField(db_index=True)),
                ('theme', models.CharField(blank=True, max_length=100)),
                ('suggested_copy', models.TextField(blank=True)),
                ('suggested_hashtags', django.contrib.postgres.fields.ArrayField(
                    base_field=models.CharField(max_length=50), blank=True, default=list, size=None
                )),
                ('suggested_cta', models.CharField(blank=True, max_length=100)),
                ('media_assets', models.JSONField(blank=True, default=list)),
                ('status', models.CharField(choices=[
                    ('draft', 'Draft'),
                    ('pending_approval', 'Pending Approval'),
                    ('approved', 'Approved'),
                    ('scheduled', 'Scheduled'),
                    ('published', 'Published'),
                    ('cancelled', 'Cancelled'),
                ], default='draft', db_index=True, max_length=20)),
                ('social_job_ids', django.contrib.postgres.fields.ArrayField(
                    base_field=models.UUIDField(), blank=True, default=list, size=None,
                    help_text='Created SocialJob IDs'
                )),
                ('ad_job_ids', django.contrib.postgres.fields.ArrayField(
                    base_field=models.UUIDField(), blank=True, default=list, size=None,
                    help_text='Created AdJob IDs'
                )),
                ('approved_by', models.UUIDField(blank=True, null=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('published_at', models.DateTimeField(blank=True, null=True)),
                ('performance_summary', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'seo_content_calendar',
                'ordering': ['scheduled_date'],
                'indexes': [
                    models.Index(fields=['scheduled_date', 'status'], name='idx_calendar_date_status'),
                    models.Index(fields=['listing_id'], name='idx_calendar_listing'),
                ],
            },
        ),
        
        # AIActionLog Model - Audit log for all AI actions
        migrations.CreateModel(
            name='AIActionLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('action_name', models.CharField(max_length=100, db_index=True)),
                ('action_category', models.CharField(choices=[
                    ('content_generation', 'Content Generation'),
                    ('analysis', 'Analysis'),
                    ('recommendation', 'Recommendation'),
                    ('automation', 'Automation'),
                ], max_length=30)),
                ('risk_level', models.CharField(choices=[
                    ('low', 'Low'),
                    ('medium', 'Medium'),
                    ('high', 'High'),
                ], max_length=10, db_index=True)),
                ('initiated_by', models.UUIDField(db_index=True)),
                ('initiated_at', models.DateTimeField(auto_now_add=True)),
                ('input_params', models.JSONField(default=dict)),
                ('output_result', models.JSONField(default=dict)),
                ('output_hash', models.CharField(max_length=64, help_text='SHA256 of output for verification')),
                ('model_used', models.CharField(blank=True, max_length=50)),
                ('model_version', models.CharField(blank=True, max_length=20)),
                ('tokens_used', models.IntegerField(default=0)),
                ('latency_ms', models.IntegerField(default=0)),
                ('status', models.CharField(choices=[
                    ('success', 'Success'),
                    ('failed', 'Failed'),
                    ('timeout', 'Timeout'),
                ], default='success', max_length=20)),
                ('error_message', models.TextField(blank=True)),
                ('requires_approval', models.BooleanField(default=False)),
                ('approval_request_id', models.UUIDField(blank=True, null=True)),
                ('was_approved', models.BooleanField(blank=True, null=True)),
                ('applied_at', models.DateTimeField(blank=True, null=True)),
                ('target_object_type', models.CharField(blank=True, max_length=50)),
                ('target_object_id', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'ai_action_logs',
                'ordering': ['-initiated_at'],
                'indexes': [
                    models.Index(fields=['action_name', 'initiated_at'], name='idx_ailog_action_time'),
                    models.Index(fields=['initiated_by', 'initiated_at'], name='idx_ailog_user_time'),
                    models.Index(fields=['risk_level', 'status'], name='idx_ailog_risk_status'),
                ],
            },
        ),
        
        # AIApprovalRequest Model - Approval workflow for high-risk AI actions
        migrations.CreateModel(
            name='AIApprovalRequest',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('ai_action_log', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='approval_request', to='core.aiactionlog')),
                ('action_type', models.CharField(max_length=50)),
                ('action_description', models.TextField()),
                ('proposed_changes', models.JSONField(default=dict)),
                ('impact_summary', models.TextField(blank=True)),
                ('estimated_impact', models.CharField(choices=[
                    ('low', 'Low'),
                    ('medium', 'Medium'),
                    ('high', 'High'),
                    ('critical', 'Critical'),
                ], default='medium', max_length=20)),
                ('required_role', models.CharField(default='admin', max_length=30)),
                ('status', models.CharField(choices=[
                    ('pending', 'Pending'),
                    ('approved', 'Approved'),
                    ('rejected', 'Rejected'),
                    ('expired', 'Expired'),
                ], default='pending', db_index=True, max_length=20)),
                ('requested_by', models.UUIDField()),
                ('requested_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField()),
                ('reviewed_by', models.UUIDField(blank=True, null=True)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('review_notes', models.TextField(blank=True)),
                ('notification_sent', models.BooleanField(default=False)),
                ('reminder_sent', models.BooleanField(default=False)),
            ],
            options={
                'db_table': 'ai_approval_requests',
                'ordering': ['-requested_at'],
                'indexes': [
                    models.Index(fields=['status', 'expires_at'], name='idx_aiapproval_status_exp'),
                    models.Index(fields=['requested_by'], name='idx_aiapproval_requestor'),
                ],
            },
        ),
        
        # WeeklyAIReport Model - Weekly performance reports
        migrations.CreateModel(
            name='WeeklyAIReport',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('report_week_start', models.DateField(db_index=True)),
                ('report_week_end', models.DateField()),
                ('report_type', models.CharField(choices=[
                    ('performance', 'Performance Summary'),
                    ('strategy', 'Strategy Recommendations'),
                    ('budget', 'Budget Analysis'),
                    ('funnel', 'Funnel Analysis'),
                ], max_length=20)),
                ('executive_summary', models.TextField()),
                ('planned_metrics', models.JSONField(default=dict)),
                ('actual_metrics', models.JSONField(default=dict)),
                ('variance_analysis', models.JSONField(default=dict)),
                ('underperforming_items', models.JSONField(default=list)),
                ('recommendations', models.JSONField(default=list)),
                ('generated_tasks', django.contrib.postgres.fields.ArrayField(
                    base_field=models.UUIDField(), blank=True, default=list, size=None,
                    help_text='Task IDs created from recommendations'
                )),
                ('status', models.CharField(choices=[
                    ('draft', 'Draft'),
                    ('pending_review', 'Pending Review'),
                    ('approved', 'Approved'),
                    ('distributed', 'Distributed'),
                ], default='draft', max_length=20)),
                ('approved_by', models.UUIDField(blank=True, null=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('distributed_at', models.DateTimeField(blank=True, null=True)),
                ('generated_at', models.DateTimeField(auto_now_add=True)),
                ('ai_model_used', models.CharField(blank=True, max_length=50)),
            ],
            options={
                'db_table': 'weekly_ai_reports',
                'ordering': ['-report_week_start'],
                'unique_together': {('report_week_start', 'report_type')},
            },
        ),
        
        # REMSTask Model - Tasks for follow-ups and actions
        migrations.CreateModel(
            name='REMSTask',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('title', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                ('task_type', models.CharField(choices=[
                    ('lead_followup', 'Lead Follow-up'),
                    ('site_visit', 'Site Visit'),
                    ('document_collection', 'Document Collection'),
                    ('campaign_optimization', 'Campaign Optimization'),
                    ('content_creation', 'Content Creation'),
                    ('approval_required', 'Approval Required'),
                    ('other', 'Other'),
                ], default='other', max_length=30)),
                ('priority', models.CharField(choices=[
                    ('low', 'Low'),
                    ('medium', 'Medium'),
                    ('high', 'High'),
                    ('urgent', 'Urgent'),
                ], default='medium', max_length=10, db_index=True)),
                ('status', models.CharField(choices=[
                    ('pending', 'Pending'),
                    ('in_progress', 'In Progress'),
                    ('completed', 'Completed'),
                    ('cancelled', 'Cancelled'),
                    ('overdue', 'Overdue'),
                ], default='pending', db_index=True, max_length=20)),
                ('assigned_to', models.UUIDField(blank=True, null=True, db_index=True)),
                ('due_date', models.DateTimeField(db_index=True)),
                ('sla_hours', models.IntegerField(default=24)),
                ('reminder_sent', models.BooleanField(default=False)),
                ('escalated', models.BooleanField(default=False)),
                ('escalated_to', models.UUIDField(blank=True, null=True)),
                ('escalated_at', models.DateTimeField(blank=True, null=True)),
                ('related_lead_id', models.UUIDField(blank=True, null=True)),
                ('related_listing_id', models.UUIDField(blank=True, null=True)),
                ('related_ai_report_id', models.UUIDField(blank=True, null=True)),
                ('source', models.CharField(choices=[
                    ('manual', 'Manual'),
                    ('ai_generated', 'AI Generated'),
                    ('workflow', 'Workflow'),
                    ('system', 'System'),
                ], default='manual', max_length=20)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('completion_notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'rems_tasks',
                'ordering': ['due_date', '-priority'],
                'indexes': [
                    models.Index(fields=['assigned_to', 'status', 'due_date'], name='idx_task_assignee_status'),
                    models.Index(fields=['priority', 'status'], name='idx_task_priority_status'),
                    models.Index(fields=['due_date'], name='idx_task_due_date'),
                ],
            },
        ),
    ]









