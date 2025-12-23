from django.db import migrations, models
import uuid
from django.conf import settings
import django.db.models.deletion


class Migration(migrations.Migration):

    initial = True

    dependencies = [
        ('core', '__first__'),
    ]

    operations = [
        migrations.CreateModel(
            name='Parcel',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('public_id', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ('title_deed_number', models.CharField(max_length=100, unique=True)),
                ('size_acres', models.DecimalField(decimal_places=2, max_digits=10)),
                ('price_kes', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)),
                ('availability_status', models.CharField(choices=[('available', 'Available'), ('reserved', 'Reserved'), ('sold_pending', 'Sold Pending'), ('sold_complete', 'Sold Complete'), ('blocked', 'Blocked')], default='available', max_length=20)),
                ('tenure', models.CharField(blank=True, max_length=50)),
                ('beaconed', models.BooleanField(default=False)),
                ('has_title_deed', models.BooleanField(default=False)),
                ('geojson', models.JSONField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('locality', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='core.locality')),
            ],
        ),
        migrations.CreateModel(
            name='Project',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('public_id', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ('name', models.CharField(max_length=255)),
                ('description', models.TextField(blank=True)),
                ('slug', models.SlugField(max_length=255, unique=True)),
                ('county', models.CharField(blank=True, max_length=100)),
                ('sub_county', models.CharField(blank=True, max_length=100)),
                ('ward', models.CharField(blank=True, max_length=100)),
                ('latitude', models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
                ('longitude', models.DecimalField(blank=True, decimal_places=6, max_digits=9, null=True)),
                ('is_active', models.BooleanField(default=True)),
                ('developer', models.CharField(max_length=255)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('parcel', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='properties.parcel')),
            ],
        ),
        migrations.CreateModel(
            name='Plot',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('public_id', models.UUIDField(default=uuid.uuid4, editable=False, unique=True)),
                ('plot_number', models.CharField(max_length=50)),
                ('size_sqm', models.DecimalField(decimal_places=2, max_digits=10)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('ready', 'Ready'), ('available', 'Available'), ('reserved', 'Reserved'), ('contracted', 'Contracted'), ('transfer_ready', 'Transfer Ready'), ('transferred', 'Transferred'), ('blocked', 'Blocked'), ('archived', 'Archived')], default='draft', max_length=20)),
                ('status_changed_at', models.DateTimeField(auto_now=True)),
                ('coordinates', models.JSONField(blank=True, null=True)),
                ('google_place_id', models.CharField(blank=True, max_length=255)),
                ('readiness_checklist', models.JSONField(blank=True, default=dict)),
                ('listing_readiness_gate_passed', models.BooleanField(default=False)),
                ('listing_readiness_passed_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('listing_readiness_passed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='plots_listing_gate_passed', to=settings.AUTH_USER_MODEL)),
                ('project', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='properties.project')),
            ],
        ),
        migrations.CreateModel(
            name='PlotStatusHistory',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('from_status', models.CharField(blank=True, choices=[('draft', 'Draft'), ('ready', 'Ready'), ('available', 'Available'), ('reserved', 'Reserved'), ('contracted', 'Contracted'), ('transfer_ready', 'Transfer Ready'), ('transferred', 'Transferred'), ('blocked', 'Blocked'), ('archived', 'Archived')], max_length=20)),
                ('to_status', models.CharField(choices=[('draft', 'Draft'), ('ready', 'Ready'), ('available', 'Available'), ('reserved', 'Reserved'), ('contracted', 'Contracted'), ('transfer_ready', 'Transfer Ready'), ('transferred', 'Transferred'), ('blocked', 'Blocked'), ('archived', 'Archived')], max_length=20)),
                ('reason', models.TextField(blank=True)),
                ('checklist_snapshot', models.JSONField(blank=True, default=dict)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('changed_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to=settings.AUTH_USER_MODEL)),
                ('plot', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='status_history', to='properties.plot')),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='project',
            index=models.Index(fields=['slug'], name='properties_project_slug_idx'),
        ),
        migrations.AddConstraint(
            model_name='project',
            constraint=models.UniqueConstraint(fields=('slug',), name='project_slug_unique'),
        ),
        migrations.AlterUniqueTogether(
            name='plot',
            unique_together={('project', 'plot_number')},
        ),
        migrations.AddIndex(
            model_name='plot',
            index=models.Index(fields=['project', 'plot_number'], name='plot_project_plot_idx'),
        ),
        migrations.AddIndex(
            model_name='plot',
            index=models.Index(fields=['status'], name='plot_status_idx'),
        ),
    ]
