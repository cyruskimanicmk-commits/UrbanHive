"""
Analytics Store Initial Migration
Creates star schema for Power BI reporting
"""
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        # Date Dimension
        migrations.CreateModel(
            name='DimDate',
            fields=[
                ('date_key', models.IntegerField(primary_key=True, help_text='YYYYMMDD format')),
                ('date', models.DateField(unique=True)),
                ('year', models.IntegerField()),
                ('quarter', models.IntegerField()),
                ('month', models.IntegerField()),
                ('month_name', models.CharField(max_length=20)),
                ('week', models.IntegerField()),
                ('day_of_year', models.IntegerField()),
                ('day_of_month', models.IntegerField()),
                ('day_of_week', models.IntegerField()),
                ('day_name', models.CharField(max_length=20)),
                ('is_weekend', models.BooleanField(default=False)),
                ('is_month_end', models.BooleanField(default=False)),
                ('is_quarter_end', models.BooleanField(default=False)),
                ('is_year_end', models.BooleanField(default=False)),
                ('fiscal_year', models.IntegerField(null=True)),
                ('fiscal_quarter', models.IntegerField(null=True)),
                ('fiscal_month', models.IntegerField(null=True)),
            ],
            options={
                'db_table': 'dim_date',
                'indexes': [
                    models.Index(fields=['date']),
                    models.Index(fields=['year', 'month']),
                    models.Index(fields=['fiscal_year', 'fiscal_quarter']),
                ],
            },
        ),

        # Location Dimension (47 Counties)
        migrations.CreateModel(
            name='DimLocation',
            fields=[
                ('location_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('county_code', models.CharField(max_length=10, unique=True, help_text='KE-001 to KE-047')),
                ('county_name', models.CharField(max_length=100)),
                ('sub_county_code', models.CharField(max_length=20, null=True, blank=True)),
                ('sub_county_name', models.CharField(max_length=100, null=True, blank=True)),
                ('ward_code', models.CharField(max_length=20, null=True, blank=True)),
                ('ward_name', models.CharField(max_length=100, null=True, blank=True)),
                ('latitude', models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)),
                ('longitude', models.DecimalField(max_digits=10, decimal_places=7, null=True, blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_location',
                'indexes': [
                    models.Index(fields=['county_code']),
                    models.Index(fields=['sub_county_code']),
                    models.Index(fields=['ward_code']),
                ],
            },
        ),

        # Project Dimension
        migrations.CreateModel(
            name='DimProject',
            fields=[
                ('project_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('project_id', models.UUIDField(unique=True, help_text='Canonical project ID')),
                ('project_name', models.CharField(max_length=200)),
                ('project_slug', models.SlugField(max_length=200)),
                ('location_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimlocation', db_column='location_key')),
                ('legal_status', models.CharField(max_length=50, null=True, blank=True)),
                ('planning_status', models.CharField(max_length=50, null=True, blank=True)),
                ('zoning_status', models.CharField(max_length=50, null=True, blank=True)),
                ('lifecycle_state', models.CharField(max_length=50, help_text='Active/Paused/Closed/Terminated/Archived')),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_project',
                'indexes': [
                    models.Index(fields=['project_id']),
                    models.Index(fields=['location_key']),
                    models.Index(fields=['lifecycle_state']),
                ],
            },
        ),

        # Parcel Dimension
        migrations.CreateModel(
            name='DimParcel',
            fields=[
                ('parcel_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('parcel_id', models.UUIDField(unique=True, help_text='Canonical parcel ID')),
                ('project_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimproject', db_column='project_key')),
                ('parcel_number', models.CharField(max_length=50)),
                ('title_number', models.CharField(max_length=100, null=True, blank=True)),
                ('acreage', models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)),
                ('size_sqm', models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)),
                ('legal_status', models.CharField(max_length=50, null=True, blank=True)),
                ('planning_status', models.CharField(max_length=50, null=True, blank=True)),
                ('tenure', models.CharField(max_length=50, null=True, blank=True, help_text='Freehold/Leasehold')),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_parcel',
                'indexes': [
                    models.Index(fields=['parcel_id']),
                    models.Index(fields=['project_key']),
                ],
            },
        ),

        # Plot Dimension
        migrations.CreateModel(
            name='DimPlot',
            fields=[
                ('plot_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('plot_id', models.UUIDField(unique=True, help_text='Canonical plot ID')),
                ('parcel_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimparcel', db_column='parcel_key')),
                ('plot_number', models.CharField(max_length=50)),
                ('block', models.CharField(max_length=50, null=True, blank=True)),
                ('acreage', models.DecimalField(max_digits=10, decimal_places=4, null=True, blank=True)),
                ('size_sqm', models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)),
                ('operational_state', models.CharField(max_length=50, help_text='Draft/Surveyed/ReadyForFinance/Reserved/SoldComplete/Archived')),
                ('ready_for_sale', models.BooleanField(default=False)),
                ('beacons_installed', models.BooleanField(default=False)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_plot',
                'indexes': [
                    models.Index(fields=['plot_id']),
                    models.Index(fields=['parcel_key']),
                    models.Index(fields=['operational_state']),
                ],
            },
        ),

        # Listing Dimension
        migrations.CreateModel(
            name='DimListing',
            fields=[
                ('listing_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('listing_id', models.UUIDField(unique=True, help_text='Canonical listing ID')),
                ('plot_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimplot', db_column='plot_key')),
                ('public_id', models.UUIDField(null=True, blank=True, help_text='Public-facing UUID')),
                ('title', models.CharField(max_length=200)),
                ('category', models.CharField(max_length=50, null=True, blank=True)),
                ('tenure', models.CharField(max_length=50, null=True, blank=True)),
                ('zoning', models.CharField(max_length=50, null=True, blank=True)),
                ('serviced', models.BooleanField(default=False)),
                ('status', models.CharField(max_length=50, help_text='draft/ready_review/approved/published/unpublished/expired/retired')),
                ('visibility', models.CharField(max_length=50, help_text='public/internal/archived')),
                ('price_kes', models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)),
                ('pricing_version', models.IntegerField(default=1)),
                ('demand_score', models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)),
                ('published_at', models.DateTimeField(null=True, blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_listing',
                'indexes': [
                    models.Index(fields=['listing_id']),
                    models.Index(fields=['plot_key']),
                    models.Index(fields=['status']),
                    models.Index(fields=['published_at']),
                ],
            },
        ),

        # Customer Dimension
        migrations.CreateModel(
            name='DimCustomer',
            fields=[
                ('customer_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('customer_id', models.UUIDField(unique=True, help_text='Canonical customer ID')),
                ('first_name', models.CharField(max_length=100, null=True, blank=True)),
                ('last_name', models.CharField(max_length=100, null=True, blank=True)),
                ('company_name', models.CharField(max_length=200, null=True, blank=True)),
                ('email', models.EmailField(max_length=255, null=True, blank=True)),
                ('phone', models.CharField(max_length=20, null=True, blank=True)),
                ('national_id', models.CharField(max_length=20, null=True, blank=True)),
                ('kra_pin', models.CharField(max_length=20, null=True, blank=True)),
                ('customer_type', models.CharField(max_length=50, help_text='Individual/Corporate')),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_customer',
                'indexes': [
                    models.Index(fields=['customer_id']),
                    models.Index(fields=['email']),
                    models.Index(fields=['phone']),
                ],
            },
        ),

        # Employee Dimension
        migrations.CreateModel(
            name='DimEmployee',
            fields=[
                ('employee_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('employee_id', models.UUIDField(unique=True, help_text='Canonical employee ID')),
                ('first_name', models.CharField(max_length=100)),
                ('last_name', models.CharField(max_length=100)),
                ('email', models.EmailField(max_length=255, unique=True)),
                ('employee_number', models.CharField(max_length=50, unique=True)),
                ('job_title', models.CharField(max_length=100, null=True, blank=True)),
                ('hire_date', models.DateField(null=True, blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_employee',
                'indexes': [
                    models.Index(fields=['employee_id']),
                    models.Index(fields=['email']),
                    models.Index(fields=['employee_number']),
                ],
            },
        ),

        # Department Dimension
        migrations.CreateModel(
            name='DimDepartment',
            fields=[
                ('department_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('department_code', models.CharField(max_length=50, unique=True)),
                ('department_name', models.CharField(max_length=100)),
                ('department_slug', models.SlugField(max_length=100)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_department',
                'indexes': [
                    models.Index(fields=['department_code']),
                ],
            },
        ),

        # Channel Dimension
        migrations.CreateModel(
            name='DimChannel',
            fields=[
                ('channel_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('channel_code', models.CharField(max_length=50, unique=True)),
                ('channel_name', models.CharField(max_length=100)),
                ('channel_type', models.CharField(max_length=50, help_text='Organic/Paid/Referral/Direct')),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_channel',
                'indexes': [
                    models.Index(fields=['channel_code']),
                ],
            },
        ),

        # Campaign Dimension
        migrations.CreateModel(
            name='DimCampaign',
            fields=[
                ('campaign_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('campaign_id', models.UUIDField(unique=True, help_text='Canonical campaign ID')),
                ('campaign_name', models.CharField(max_length=200)),
                ('campaign_code', models.CharField(max_length=50, null=True, blank=True)),
                ('channel_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimchannel', db_column='channel_key', null=True, blank=True)),
                ('platform', models.CharField(max_length=50, null=True, blank=True, help_text='Meta/Google/LinkedIn/etc.')),
                ('start_date', models.DateField(null=True, blank=True)),
                ('end_date', models.DateField(null=True, blank=True)),
                ('budget_kes', models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_campaign',
                'indexes': [
                    models.Index(fields=['campaign_id']),
                    models.Index(fields=['channel_key']),
                    models.Index(fields=['start_date', 'end_date']),
                ],
            },
        ),

        # Consent Status Dimension
        migrations.CreateModel(
            name='DimConsentStatus',
            fields=[
                ('consent_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('consent_code', models.CharField(max_length=50, unique=True)),
                ('consent_name', models.CharField(max_length=100)),
                ('consent_type', models.CharField(max_length=50, help_text='Marketing/DataProcessing/ThirdParty')),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'dim_consent_status',
                'indexes': [
                    models.Index(fields=['consent_code']),
                ],
            },
        ),

        # Security Bridge Table (RBAC Scope Mapping)
        migrations.CreateModel(
            name='BridgeSecurity',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('user_id', models.UUIDField(help_text='Entra ID user ID')),
                ('user_email', models.EmailField(max_length=255)),
                ('county_code', models.CharField(max_length=10, null=True, blank=True)),
                ('project_id', models.UUIDField(null=True, blank=True)),
                ('department_code', models.CharField(max_length=50, null=True, blank=True)),
                ('role', models.CharField(max_length=50)),
                ('is_admin', models.BooleanField(default=False)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'bridge_security',
                'indexes': [
                    models.Index(fields=['user_id']),
                    models.Index(fields=['user_email']),
                    models.Index(fields=['county_code']),
                    models.Index(fields=['project_id']),
                    models.Index(fields=['department_code']),
                    models.Index(fields=['user_id', 'county_code', 'project_id', 'department_code']),
                ],
            },
        ),

        # Fact: Leads
        migrations.CreateModel(
            name='FactLeads',
            fields=[
                ('lead_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('lead_id', models.UUIDField(unique=True, help_text='Canonical lead ID')),
                ('date_key', models.IntegerField()),
                ('customer_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcustomer', db_column='customer_key')),
                ('listing_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimlisting', db_column='listing_key', null=True, blank=True)),
                ('channel_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimchannel', db_column='channel_key', null=True, blank=True)),
                ('campaign_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcampaign', db_column='campaign_key', null=True, blank=True)),
                ('source', models.CharField(max_length=100, null=True, blank=True)),
                ('qualification_score', models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)),
                ('status', models.CharField(max_length=50, help_text='New/Qualified/Converted/Lost')),
                ('converted_to_deal', models.BooleanField(default=False)),
                ('deal_id', models.UUIDField(null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='REMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_leads',
                'indexes': [
                    models.Index(fields=['lead_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['customer_key']),
                    models.Index(fields=['listing_key']),
                    models.Index(fields=['campaign_key']),
                    models.Index(fields=['status']),
                    models.Index(fields=['created_at']),
                ],
            },
        ),

        # Fact: Sessions
        migrations.CreateModel(
            name='FactSessions',
            fields=[
                ('session_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('session_id', models.UUIDField(unique=True, help_text='Canonical session ID')),
                ('date_key', models.IntegerField()),
                ('customer_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcustomer', db_column='customer_key', null=True, blank=True)),
                ('listing_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimlisting', db_column='listing_key', null=True, blank=True)),
                ('channel_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimchannel', db_column='channel_key', null=True, blank=True)),
                ('campaign_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcampaign', db_column='campaign_key', null=True, blank=True)),
                ('utm_source', models.CharField(max_length=100, null=True, blank=True)),
                ('utm_medium', models.CharField(max_length=100, null=True, blank=True)),
                ('utm_campaign', models.CharField(max_length=100, null=True, blank=True)),
                ('gclid', models.CharField(max_length=200, null=True, blank=True)),
                ('fbclid', models.CharField(max_length=200, null=True, blank=True)),
                ('page_views', models.IntegerField(default=0)),
                ('duration_seconds', models.IntegerField(null=True, blank=True)),
                ('bounce', models.BooleanField(default=False)),
                ('converted', models.BooleanField(default=False)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='Website')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_sessions',
                'indexes': [
                    models.Index(fields=['session_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['customer_key']),
                    models.Index(fields=['listing_key']),
                    models.Index(fields=['campaign_key']),
                    models.Index(fields=['created_at']),
                ],
            },
        ),

        # Fact: Qualified Actions
        migrations.CreateModel(
            name='FactQualifiedActions',
            fields=[
                ('action_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('action_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('customer_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcustomer', db_column='customer_key')),
                ('listing_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimlisting', db_column='listing_key', null=True, blank=True)),
                ('channel_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimchannel', db_column='channel_key', null=True, blank=True)),
                ('campaign_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcampaign', db_column='campaign_key', null=True, blank=True)),
                ('action_type', models.CharField(max_length=50, help_text='FormSubmit/VisitBook/ReservationRequest/Download')),
                ('action_value_kes', models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='Website')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_qualified_actions',
                'indexes': [
                    models.Index(fields=['action_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['customer_key']),
                    models.Index(fields=['action_type']),
                    models.Index(fields=['created_at']),
                ],
            },
        ),

        # Fact: Deals
        migrations.CreateModel(
            name='FactDeals',
            fields=[
                ('deal_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('deal_id', models.UUIDField(unique=True, help_text='Canonical deal ID')),
                ('date_key', models.IntegerField()),
                ('customer_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcustomer', db_column='customer_key')),
                ('listing_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimlisting', db_column='listing_key')),
                ('plot_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimplot', db_column='plot_key')),
                ('project_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimproject', db_column='project_key')),
                ('employee_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimemployee', db_column='employee_key', null=True, blank=True)),
                ('deal_reference', models.CharField(max_length=50, unique=True)),
                ('total_price_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('deposit_amount_kes', models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)),
                ('status', models.CharField(max_length=50, help_text='pending/active/completed/cancelled')),
                ('sales_stage', models.CharField(max_length=50, null=True, blank=True)),
                ('time_to_close_days', models.IntegerField(null=True, blank=True)),
                ('commission_due_kes', models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='REMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_deals',
                'indexes': [
                    models.Index(fields=['deal_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['customer_key']),
                    models.Index(fields=['listing_key']),
                    models.Index(fields=['project_key']),
                    models.Index(fields=['status']),
                    models.Index(fields=['created_at']),
                ],
            },
        ),

        # Fact: Payment Schedules
        migrations.CreateModel(
            name='FactPaymentSchedules',
            fields=[
                ('schedule_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('schedule_id', models.UUIDField(unique=True, help_text='Canonical payment schedule ID')),
                ('date_key', models.IntegerField()),
                ('deal_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.factdeals', db_column='deal_key')),
                ('schedule_name', models.CharField(max_length=200)),
                ('total_amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('deposit_percent', models.DecimalField(max_digits=5, decimal_places=2)),
                ('installment_count', models.IntegerField()),
                ('installment_amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('status', models.CharField(max_length=50, help_text='draft/active/completed/cancelled')),
                ('start_date', models.DateField(null=True, blank=True)),
                ('end_date', models.DateField(null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_payment_schedules',
                'indexes': [
                    models.Index(fields=['schedule_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['deal_key']),
                    models.Index(fields=['status']),
                ],
            },
        ),

        # Fact: Receivables
        migrations.CreateModel(
            name='FactReceivables',
            fields=[
                ('receivable_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('receivable_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('deal_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.factdeals', db_column='deal_key')),
                ('invoice_id', models.UUIDField(null=True, blank=True)),
                ('schedule_id', models.UUIDField(null=True, blank=True)),
                ('customer_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcustomer', db_column='customer_key')),
                ('project_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimproject', db_column='project_key')),
                ('receivable_amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('paid_amount_kes', models.DecimalField(max_digits=15, decimal_places=2, default=0)),
                ('outstanding_amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('due_date', models.DateField()),
                ('days_overdue', models.IntegerField(default=0)),
                ('aging_bucket', models.CharField(max_length=50, null=True, blank=True, help_text='Current/1-30/31-60/61-90/90+')),
                ('status', models.CharField(max_length=50, help_text='outstanding/paid/overdue/written_off')),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_receivables',
                'indexes': [
                    models.Index(fields=['receivable_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['deal_key']),
                    models.Index(fields=['customer_key']),
                    models.Index(fields=['due_date']),
                    models.Index(fields=['status']),
                    models.Index(fields=['aging_bucket']),
                ],
            },
        ),

        # Fact: Cleared Milestones
        migrations.CreateModel(
            name='FactClearedMilestones',
            fields=[
                ('milestone_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('milestone_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('deal_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.factdeals', db_column='deal_key')),
                ('receipt_id', models.UUIDField(null=True, blank=True)),
                ('schedule_id', models.UUIDField(null=True, blank=True)),
                ('milestone_type', models.CharField(max_length=50, help_text='Deposit/FinalPayment/Installment')),
                ('amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('cleared_at', models.DateTimeField()),
                ('transaction_reference', models.CharField(max_length=100, null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_cleared_milestones',
                'indexes': [
                    models.Index(fields=['milestone_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['deal_key']),
                    models.Index(fields=['receipt_id']),
                    models.Index(fields=['cleared_at']),
                ],
            },
        ),

        # Fact: Receipts
        migrations.CreateModel(
            name='FactReceipts',
            fields=[
                ('receipt_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('receipt_id', models.UUIDField(unique=True, help_text='Canonical receipt ID')),
                ('date_key', models.IntegerField()),
                ('deal_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.factdeals', db_column='deal_key')),
                ('customer_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcustomer', db_column='customer_key')),
                ('project_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimproject', db_column='project_key')),
                ('journal_id', models.UUIDField(null=True, blank=True)),
                ('amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('payment_method', models.CharField(max_length=50, help_text='mpesa/bank/cash')),
                ('mpesa_receipt_number', models.CharField(max_length=50, null=True, blank=True, unique=True)),
                ('bank_reference', models.CharField(max_length=100, null=True, blank=True)),
                ('reconciled', models.BooleanField(default=False)),
                ('reconciled_at', models.DateTimeField(null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_receipts',
                'indexes': [
                    models.Index(fields=['receipt_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['deal_key']),
                    models.Index(fields=['customer_key']),
                    models.Index(fields=['reconciled']),
                    models.Index(fields=['created_at']),
                ],
            },
        ),

        # Fact: Refunds
        migrations.CreateModel(
            name='FactRefunds',
            fields=[
                ('refund_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('refund_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('deal_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.factdeals', db_column='deal_key')),
                ('receipt_id', models.UUIDField(null=True, blank=True)),
                ('customer_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcustomer', db_column='customer_key')),
                ('amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('reason', models.TextField(null=True, blank=True)),
                ('status', models.CharField(max_length=50, help_text='pending/approved/processed/reversed')),
                ('approved_at', models.DateTimeField(null=True, blank=True)),
                ('approved_by', models.UUIDField(null=True, blank=True)),
                ('processed_at', models.DateTimeField(null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_refunds',
                'indexes': [
                    models.Index(fields=['refund_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['deal_key']),
                    models.Index(fields=['status']),
                ],
            },
        ),

        # Fact: Chargebacks
        migrations.CreateModel(
            name='FactChargebacks',
            fields=[
                ('chargeback_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('chargeback_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('deal_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.factdeals', db_column='deal_key')),
                ('receipt_id', models.UUIDField(null=True, blank=True)),
                ('amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('reason', models.TextField(null=True, blank=True)),
                ('status', models.CharField(max_length=50, help_text='pending/disputed/won/lost')),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_chargebacks',
                'indexes': [
                    models.Index(fields=['chargeback_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['deal_key']),
                ],
            },
        ),

        # Fact: Journals
        migrations.CreateModel(
            name='FactJournals',
            fields=[
                ('journal_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('journal_id', models.UUIDField(unique=True, help_text='Canonical journal ID')),
                ('date_key', models.IntegerField()),
                ('posting_date', models.DateField()),
                ('project_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimproject', db_column='project_key', null=True, blank=True)),
                ('department_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimdepartment', db_column='department_key', null=True, blank=True)),
                ('journal_type', models.CharField(max_length=50, help_text='sale/receipt/payment/refund/adjustment')),
                ('account_from_code', models.CharField(max_length=50)),
                ('account_to_code', models.CharField(max_length=50)),
                ('debit_amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('credit_amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('description', models.TextField(null=True, blank=True)),
                ('source_document_id', models.UUIDField(null=True, blank=True)),
                ('source_document_type', models.CharField(max_length=50, null=True, blank=True)),
                ('status', models.CharField(max_length=50, help_text='draft/posted/reversed')),
                ('approved_by', models.UUIDField(null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_journals',
                'indexes': [
                    models.Index(fields=['journal_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['posting_date']),
                    models.Index(fields=['project_key']),
                    models.Index(fields=['status']),
                    models.Index(fields=['account_from_code', 'account_to_code']),
                ],
            },
        ),

        # Fact: Inventory Movements
        migrations.CreateModel(
            name='FactInventoryMovements',
            fields=[
                ('movement_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('movement_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('plot_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimplot', db_column='plot_key')),
                ('listing_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimlisting', db_column='listing_key', null=True, blank=True)),
                ('project_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimproject', db_column='project_key')),
                ('movement_type', models.CharField(max_length=50, help_text='Available/Reserved/Sold/Archived')),
                ('from_state', models.CharField(max_length=50, null=True, blank=True)),
                ('to_state', models.CharField(max_length=50)),
                ('moved_at', models.DateTimeField()),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='REMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_inventory_movements',
                'indexes': [
                    models.Index(fields=['movement_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['plot_key']),
                    models.Index(fields=['project_key']),
                    models.Index(fields=['movement_type']),
                ],
            },
        ),

        # Fact: Commissions
        migrations.CreateModel(
            name='FactCommissions',
            fields=[
                ('commission_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('commission_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('deal_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.factdeals', db_column='deal_key')),
                ('employee_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimemployee', db_column='employee_key')),
                ('project_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimproject', db_column='project_key')),
                ('commission_rate', models.DecimalField(max_digits=5, decimal_places=2)),
                ('deal_amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('commission_amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('status', models.CharField(max_length=50, help_text='pending/approved/paid')),
                ('paid_at', models.DateTimeField(null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_commissions',
                'indexes': [
                    models.Index(fields=['commission_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['deal_key']),
                    models.Index(fields=['employee_key']),
                    models.Index(fields=['status']),
                ],
            },
        ),

        # Fact: Procurement Spend
        migrations.CreateModel(
            name='FactProcurementSpend',
            fields=[
                ('spend_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('spend_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('project_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimproject', db_column='project_key', null=True, blank=True)),
                ('department_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimdepartment', db_column='department_key')),
                ('vendor_id', models.UUIDField(null=True, blank=True)),
                ('purchase_order_id', models.UUIDField(null=True, blank=True)),
                ('amount_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('category', models.CharField(max_length=100, null=True, blank=True)),
                ('status', models.CharField(max_length=50, help_text='pending/approved/paid')),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_procurement_spend',
                'indexes': [
                    models.Index(fields=['spend_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['project_key']),
                    models.Index(fields=['department_key']),
                ],
            },
        ),

        # Fact: Payroll Summaries
        migrations.CreateModel(
            name='FactPayrollSummaries',
            fields=[
                ('payroll_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('payroll_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('employee_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimemployee', db_column='employee_key')),
                ('department_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimdepartment', db_column='department_key')),
                ('gross_salary_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('tax_withheld_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('net_salary_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('pay_period_start', models.DateField()),
                ('pay_period_end', models.DateField()),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='AFMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_payroll_summaries',
                'indexes': [
                    models.Index(fields=['payroll_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['employee_key']),
                    models.Index(fields=['department_key']),
                    models.Index(fields=['pay_period_start', 'pay_period_end']),
                ],
            },
        ),

        # Fact: Marketing Performance
        migrations.CreateModel(
            name='FactMarketingPerformance',
            fields=[
                ('performance_key', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('performance_id', models.UUIDField(unique=True)),
                ('date_key', models.IntegerField()),
                ('campaign_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimcampaign', db_column='campaign_key')),
                ('channel_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimchannel', db_column='channel_key')),
                ('listing_key', models.ForeignKey(on_delete=django.db.models.deletion.DO_NOTHING, to='analytics.dimlisting', db_column='listing_key', null=True, blank=True)),
                ('ad_id', models.UUIDField(null=True, blank=True)),
                ('impressions', models.IntegerField(default=0)),
                ('clicks', models.IntegerField(default=0)),
                ('conversions', models.IntegerField(default=0)),
                ('spend_kes', models.DecimalField(max_digits=15, decimal_places=2)),
                ('revenue_kes', models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)),
                ('ctr', models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)),
                ('cpc_kes', models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)),
                ('cpa_kes', models.DecimalField(max_digits=10, decimal_places=2, null=True, blank=True)),
                ('roas', models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)),
                ('correlation_id', models.UUIDField(null=True, blank=True)),
                ('source_system', models.CharField(max_length=50, default='REMS')),
                ('deep_link_url', models.URLField(null=True, blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'fact_marketing_performance',
                'indexes': [
                    models.Index(fields=['performance_id']),
                    models.Index(fields=['date_key']),
                    models.Index(fields=['campaign_key']),
                    models.Index(fields=['channel_key']),
                    models.Index(fields=['ad_id']),
                ],
            },
        ),

        # Analytics Refresh Log
        migrations.CreateModel(
            name='AnalyticsRefreshLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('refresh_id', models.UUIDField(unique=True)),
                ('dataset_name', models.CharField(max_length=100)),
                ('refresh_type', models.CharField(max_length=50, help_text='scheduled/event_triggered/manual')),
                ('status', models.CharField(max_length=50, help_text='started/completed/failed')),
                ('started_at', models.DateTimeField()),
                ('completed_at', models.DateTimeField(null=True, blank=True)),
                ('duration_seconds', models.IntegerField(null=True, blank=True)),
                ('rows_processed', models.IntegerField(null=True, blank=True)),
                ('error_message', models.TextField(null=True, blank=True)),
                ('quality_checks_passed', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'analytics_refresh_log',
                'indexes': [
                    models.Index(fields=['refresh_id']),
                    models.Index(fields=['dataset_name']),
                    models.Index(fields=['status']),
                    models.Index(fields=['started_at']),
                ],
            },
        ),

        # Analytics Quality Log
        migrations.CreateModel(
            name='AnalyticsQualityLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('check_id', models.UUIDField(unique=True)),
                ('check_name', models.CharField(max_length=100)),
                ('check_type', models.CharField(max_length=50, help_text='double_entry/subledger_gl/milestone_integrity')),
                ('status', models.CharField(max_length=50, help_text='passed/failed')),
                ('expected_value', models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)),
                ('actual_value', models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)),
                ('variance', models.DecimalField(max_digits=20, decimal_places=2, null=True, blank=True)),
                ('error_message', models.TextField(null=True, blank=True)),
                ('checked_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'analytics_quality_log',
                'indexes': [
                    models.Index(fields=['check_id']),
                    models.Index(fields=['check_name']),
                    models.Index(fields=['status']),
                    models.Index(fields=['checked_at']),
                ],
            },
        ),

        # Analytics Audit Log
        migrations.CreateModel(
            name='AnalyticsAuditLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, primary_key=True, editable=False)),
                ('event_id', models.UUIDField(unique=True)),
                ('event_type', models.CharField(max_length=50, help_text='refresh/view/export/embed_token')),
                ('user_id', models.UUIDField()),
                ('user_email', models.EmailField(max_length=255)),
                ('device_id', models.UUIDField(null=True, blank=True)),
                ('report_name', models.CharField(max_length=200, null=True, blank=True)),
                ('dataset_name', models.CharField(max_length=100, null=True, blank=True)),
                ('filters_applied', models.JSONField(null=True, blank=True)),
                ('rows_exported', models.IntegerField(null=True, blank=True)),
                ('export_format', models.CharField(max_length=50, null=True, blank=True)),
                ('scopes_applied', models.JSONField(null=True, blank=True)),
                ('occurred_at', models.DateTimeField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'analytics_audit_log',
                'indexes': [
                    models.Index(fields=['event_id']),
                    models.Index(fields=['event_type']),
                    models.Index(fields=['user_id']),
                    models.Index(fields=['user_email']),
                    models.Index(fields=['occurred_at']),
                ],
            },
        ),
    ]







