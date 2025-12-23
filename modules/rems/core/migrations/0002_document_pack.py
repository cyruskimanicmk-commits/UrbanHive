# Generated migration for document pack models

from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('core', '0001_project_governance'),
    ]

    operations = [
        migrations.CreateModel(
            name='DocumentPack',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('entity_type', models.CharField(max_length=50)),
                ('entity_id', models.UUIDField()),
                ('pack_type', models.CharField(choices=[('deal', 'Deal Documents'), ('kyc', 'KYC Documents'), ('closure', 'Project Closure'), ('legal', 'Legal Documents'), ('finance', 'Financial Documents'), ('compliance', 'Compliance Documents')], max_length=20)),
                ('name', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('submitted', 'Submitted'), ('under_review', 'Under Review'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('archived', 'Archived')], default='draft', max_length=20)),
                ('required_documents', models.JSONField(default=list, help_text='List of required document types')),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('rejection_reason', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('approved_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='approved_document_packs', to='integration_layer.user')),
                ('submitted_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='submitted_document_packs', to='integration_layer.user')),
            ],
            options={
                'db_table': 'document_packs',
                'indexes': [models.Index(fields=['entity_type', 'entity_id']), models.Index(fields=['pack_type', 'status'])],
                'unique_together': {('entity_type', 'entity_id', 'pack_type')},
            },
        ),
        migrations.CreateModel(
            name='DocumentPackItem',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('document_type', models.CharField(max_length=100)),
                ('name', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('attached', 'Attached'), ('verified', 'Verified'), ('rejected', 'Rejected')], default='pending', max_length=20)),
                ('is_required', models.BooleanField(default=True)),
                ('file_path', models.CharField(blank=True, max_length=500)),
                ('file_name', models.CharField(blank=True, max_length=255)),
                ('file_size', models.PositiveIntegerField(blank=True, null=True)),
                ('mime_type', models.CharField(blank=True, max_length=100)),
                ('verified_at', models.DateTimeField(blank=True, null=True)),
                ('verification_notes', models.TextField(blank=True)),
                ('rejection_reason', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('document_pack', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='items', to='core.documentpack')),
                ('verified_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='verified_documents', to='integration_layer.user')),
            ],
            options={
                'db_table': 'document_pack_items',
                'indexes': [models.Index(fields=['document_pack', 'document_type']), models.Index(fields=['status'])],
                'unique_together': {('document_pack', 'document_type')},
            },
        ),
    ]
