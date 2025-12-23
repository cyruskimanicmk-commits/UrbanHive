from django.db import migrations, models
import django.db.models.deletion
import django.contrib.postgres.fields.jsonb
import uuid
import django.core.validators
from django.conf import settings


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('properties', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='Category',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100, unique=True)),
                ('description', models.TextField(blank=True)),
                ('icon', models.CharField(blank=True, max_length=50)),
            ],
            options={
                'verbose_name_plural': 'Categories',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='Location',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('gps_coordinates', models.CharField(blank=True, max_length=100)),
                ('level', models.PositiveSmallIntegerField(help_text='0=Country, 1=County, 2=Constituency, 3=Ward, 4=Area')),
                ('parent', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='children', to='listings.location')),
            ],
            options={
                'ordering': ['level', 'name'],
            },
        ),
        migrations.CreateModel(
            name='SubCategory',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('description', models.TextField(blank=True)),
                ('category', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='subcategories', to='listings.category')),
            ],
            options={
                'verbose_name_plural': 'Subcategories',
                'ordering': ['category__name', 'name'],
                'unique_together': {('name', 'category')},
            },
        ),
        migrations.CreateModel(
            name='InventoryItem',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('title_reference', models.CharField(help_text='Official title deed number', max_length=100, unique=True)),
                ('size_sqm', models.DecimalField(decimal_places=2, max_digits=12, validators=[django.core.validators.MinValueValidator(0.01)])),
                ('tenure_type', models.CharField(choices=[('freehold', 'Freehold'), ('leasehold', 'Leasehold'), ('commonhold', 'Commonhold'), ('strata', 'Strata Title')], max_length=20)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('metadata', django.contrib.postgres.fields.jsonb.JSONField(blank=True, default=dict)),
                ('location', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='listings.location')),
            ],
        ),
        migrations.CreateModel(
            name='Listing',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('public_id', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ('category', models.CharField(choices=[('residential', 'Residential'), ('commercial', 'Commercial'), ('agribusiness', 'Agribusiness'), ('industrial', 'Industrial'), ('mixed_use', 'Mixed Use'), ('hospitality_leisure', 'Hospitality and Leisure'), ('institutional', 'Institutional'), ('land_banking', 'Land Banking'), ('development_ready', 'Development Ready Subdivision')], max_length=50)),
                ('tenure', models.CharField(max_length=50)),
                ('zoning', models.CharField(max_length=50)),
                ('serviced', models.BooleanField(default=False)),
                ('topography', models.CharField(max_length=50)),
                ('access', models.CharField(max_length=50)),
                ('risk_profile', models.CharField(max_length=50)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('ready_review', 'Ready for Review'), ('approved', 'Approved'), ('published', 'Published'), ('unpublished', 'Unpublished'), ('expired', 'Expired'), ('retired', 'Retired')], default='draft', max_length=20)),
                ('price', models.DecimalField(decimal_places=2, max_digits=15)),
                ('pricing_version', models.PositiveIntegerField(default=1)),
                ('media', models.JSONField(default=list)),
                ('due_diligence_flags', models.JSONField(default=dict)),
                ('readiness_evidence', models.JSONField(blank=True, default=dict)),
                ('readiness_checked_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='created_listings', to=settings.AUTH_USER_MODEL)),
                ('plot', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='listing', to='properties.plot')),
            ],
        ),
        migrations.CreateModel(
            name='ListingMedia',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('file', models.FileField(upload_to='listings/media/')),
                ('media_type', models.CharField(choices=[('image', 'Image'), ('video', 'Video'), ('document', 'Document'), ('floor_plan', 'Floor Plan'), ('title_deed', 'Title Deed')], max_length=20)),
                ('caption', models.CharField(blank=True, max_length=255)),
                ('is_primary', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('metadata', django.contrib.postgres.fields.jsonb.JSONField(blank=True, default=dict)),
                ('listing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='media_files', to='listings.listing')),
            ],
        ),
        migrations.CreateModel(
            name='ListingPriceHistory',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('old_price', models.DecimalField(decimal_places=2, max_digits=15)),
                ('new_price', models.DecimalField(decimal_places=2, max_digits=15)),
                ('changed_at', models.DateTimeField(auto_now_add=True)),
                ('reason', models.TextField(blank=True)),
                ('changed_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ('listing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='price_history', to='listings.listing')),
            ],
            options={
                'verbose_name_plural': 'Listing price history',
                'ordering': ['-changed_at'],
            },
        ),
        migrations.CreateModel(
            name='ListingStatusHistory',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('old_status', models.CharField(blank=True, choices=[('draft', 'Draft'), ('ready_review', 'Ready for Review'), ('approved', 'Approved'), ('published', 'Published'), ('unpublished', 'Unpublished'), ('expired', 'Expired'), ('retired', 'Retired')], max_length=20)),
                ('new_status', models.CharField(choices=[('draft', 'Draft'), ('ready_review', 'Ready for Review'), ('approved', 'Approved'), ('published', 'Published'), ('unpublished', 'Unpublished'), ('expired', 'Expired'), ('retired', 'Retired')], max_length=20)),
                ('changed_at', models.DateTimeField(auto_now_add=True)),
                ('notes', models.TextField(blank=True)),
                ('checklist_snapshot', models.JSONField(blank=True, default=dict)),
                ('changed_by', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to=settings.AUTH_USER_MODEL)),
                ('listing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='status_history', to='listings.listing')),
            ],
            options={
                'verbose_name_plural': 'Listing status history',
                'ordering': ['-changed_at'],
            },
        ),
        migrations.CreateModel(
            name='PaymentPlan',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('name', models.CharField(max_length=100)),
                ('description', models.TextField(blank=True)),
                ('is_active', models.BooleanField(default=True)),
                ('terms', django.contrib.postgres.fields.jsonb.JSONField(help_text='Structured payment terms and schedule')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
        ),
        migrations.CreateModel(
            name='DemandScore',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('score', models.FloatField(default=0.0, help_text='Calculated demand score (0-1)')),
                ('last_updated', models.DateTimeField(auto_now=True)),
                ('metrics', django.contrib.postgres.fields.jsonb.JSONField(default=dict, help_text='Detailed metrics used to calculate the score')),
                ('listing', models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name='demand_score', to='listings.listing')),
            ],
        ),
        migrations.CreateModel(
            name='ListingPaymentPlan',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('is_active', models.BooleanField(default=True)),
                ('terms_override', django.contrib.postgres.fields.jsonb.JSONField(blank=True, default=dict, help_text='Custom terms that override the default payment plan')),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('listing', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='payment_plans', to='listings.listing')),
                ('payment_plan', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, to='listings.paymentplan')),
            ],
            options={
                'ordering': ['created_at'],
                'unique_together': {('listing', 'payment_plan')},
            },
        ),
        migrations.AddIndex(
            model_name='demandscore',
            index=models.Index(fields=['score', 'last_updated'], name='demand_score_idx'),
        ),
    ]
