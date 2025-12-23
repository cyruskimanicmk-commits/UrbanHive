"""
Migration for Canonical Entity Registry.
"""
from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name='CanonicalEntity',
            fields=[
                ('id', models.UUIDField(
                    default=uuid.uuid4,
                    editable=False,
                    primary_key=True,
                    serialize=False
                )),
                ('entity_type', models.CharField(
                    choices=[
                        ('LISTING', 'Listing'),
                        ('PLOT', 'Plot'),
                        ('PARCEL', 'Parcel'),
                        ('PROJECT', 'Project'),
                        ('DEAL', 'Deal'),
                        ('RESERVATION', 'Reservation'),
                        ('CUSTOMER', 'Customer'),
                        ('LEAD', 'Lead'),
                        ('VENDOR', 'Vendor'),
                        ('EMPLOYEE', 'Employee'),
                        ('RECEIPT', 'Receipt'),
                        ('INVOICE', 'Invoice'),
                        ('JOURNAL', 'Journal'),
                        ('PAYMENT_SCHEDULE', 'Payment Schedule'),
                        ('SCHEDULE_LINE', 'Schedule Line'),
                        ('REFUND', 'Refund'),
                        ('CAMPAIGN', 'Campaign'),
                        ('AD_SET', 'Ad Set'),
                        ('AD', 'Ad'),
                        ('SOCIAL_JOB', 'Social Job'),
                        ('LANDING_PAGE_VARIANT', 'Landing Page Variant'),
                        ('DOCUMENT_PACK', 'Document Pack'),
                        ('EXPORT_JOB', 'Export Job'),
                        ('MESSAGE_CAMPAIGN', 'Message Campaign'),
                    ],
                    db_index=True,
                    max_length=50
                )),
                ('entity_id', models.UUIDField(
                    db_index=True,
                    help_text='Shared UUID for the entity across modules'
                )),
                ('source_system', models.CharField(
                    choices=[
                        ('WEBSITE', 'Public Website'),
                        ('REMS', 'Real Estate Management System'),
                        ('AFMS', 'Accounting & Finance Management System'),
                        ('INTEGRATION_LAYER', 'Integration Layer'),
                        ('CRM', 'External CRM'),
                        ('PAYMENT_GATEWAY', 'Payment Gateway'),
                    ],
                    help_text='System that first registered this canonical entity',
                    max_length=50
                )),
                ('ownership_boundary', models.CharField(
                    choices=[
                        ('REMS_OWNED', 'REMS Owns Write'),
                        ('AFMS_OWNED', 'AFMS Owns Write'),
                        ('SHARED_READ', 'Read from Either'),
                    ],
                    default='SHARED_READ',
                    help_text='Which system owns write operations',
                    max_length=50
                )),
                ('metadata', models.JSONField(
                    blank=True,
                    default=dict,
                    help_text='Correlation IDs and arbitrary metadata'
                )),
                ('checksum', models.CharField(
                    blank=True,
                    help_text='SHA256 checksum of metadata for drift detection',
                    max_length=64
                )),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('retired_at', models.DateTimeField(blank=True, null=True)),
            ],
            options={
                'db_table': 'canonical_entities',
                'verbose_name': 'Canonical Entity',
                'verbose_name_plural': 'Canonical Entities',
            },
        ),
        migrations.AddIndex(
            model_name='canonicalentity',
            index=models.Index(fields=['entity_type', 'entity_id'], name='canonical_e_entity__a1b2c3_idx'),
        ),
        migrations.AddIndex(
            model_name='canonicalentity',
            index=models.Index(fields=['source_system', 'created_at'], name='canonical_e_source__d4e5f6_idx'),
        ),
        migrations.AddIndex(
            model_name='canonicalentity',
            index=models.Index(fields=['ownership_boundary'], name='canonical_e_ownersh_g7h8i9_idx'),
        ),
        migrations.AlterUniqueTogether(
            name='canonicalentity',
            unique_together={('entity_type', 'entity_id')},
        ),
        migrations.CreateModel(
            name='CanonicalRelationship',
            fields=[
                ('id', models.UUIDField(
                    default=uuid.uuid4,
                    editable=False,
                    primary_key=True,
                    serialize=False
                )),
                ('parent_type', models.CharField(
                    choices=[
                        ('LISTING', 'Listing'),
                        ('PLOT', 'Plot'),
                        ('PARCEL', 'Parcel'),
                        ('PROJECT', 'Project'),
                        ('DEAL', 'Deal'),
                        ('RESERVATION', 'Reservation'),
                        ('CUSTOMER', 'Customer'),
                        ('LEAD', 'Lead'),
                        ('VENDOR', 'Vendor'),
                        ('EMPLOYEE', 'Employee'),
                        ('RECEIPT', 'Receipt'),
                        ('INVOICE', 'Invoice'),
                        ('JOURNAL', 'Journal'),
                        ('PAYMENT_SCHEDULE', 'Payment Schedule'),
                        ('SCHEDULE_LINE', 'Schedule Line'),
                        ('REFUND', 'Refund'),
                        ('CAMPAIGN', 'Campaign'),
                        ('AD_SET', 'Ad Set'),
                        ('AD', 'Ad'),
                        ('SOCIAL_JOB', 'Social Job'),
                        ('LANDING_PAGE_VARIANT', 'Landing Page Variant'),
                        ('DOCUMENT_PACK', 'Document Pack'),
                        ('EXPORT_JOB', 'Export Job'),
                        ('MESSAGE_CAMPAIGN', 'Message Campaign'),
                    ],
                    max_length=50
                )),
                ('parent_id', models.UUIDField()),
                ('child_type', models.CharField(
                    choices=[
                        ('LISTING', 'Listing'),
                        ('PLOT', 'Plot'),
                        ('PARSEL', 'Parcel'),
                        ('PROJECT', 'Project'),
                        ('DEAL', 'Deal'),
                        ('RESERVATION', 'Reservation'),
                        ('CUSTOMER', 'Customer'),
                        ('LEAD', 'Lead'),
                        ('VENDOR', 'Vendor'),
                        ('EMPLOYEE', 'Employee'),
                        ('RECEIPT', 'Receipt'),
                        ('INVOICE', 'Invoice'),
                        ('JOURNAL', 'Journal'),
                        ('PAYMENT_SCHEDULE', 'Payment Schedule'),
                        ('SCHEDULE_LINE', 'Schedule Line'),
                        ('REFUND', 'Refund'),
                        ('CAMPAIGN', 'Campaign'),
                        ('AD_SET', 'Ad Set'),
                        ('AD', 'Ad'),
                        ('SOCIAL_JOB', 'Social Job'),
                        ('LANDING_PAGE_VARIANT', 'Landing Page Variant'),
                        ('DOCUMENT_PACK', 'Document Pack'),
                        ('EXPORT_JOB', 'Export Job'),
                        ('MESSAGE_CAMPAIGN', 'Message Campaign'),
                    ],
                    max_length=50
                )),
                ('child_id', models.UUIDField()),
                ('relationship_type', models.CharField(
                    help_text="e.g., 'belongs_to', 'has_many', 'references'",
                    max_length=50
                )),
                ('created_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'canonical_relationships',
            },
        ),
        migrations.AddIndex(
            model_name='canonicalrelationship',
            index=models.Index(fields=['parent_type', 'parent_id'], name='canonical_r_parent__j1k2l3_idx'),
        ),
        migrations.AddIndex(
            model_name='canonicalrelationship',
            index=models.Index(fields=['child_type', 'child_id'], name='canonical_r_child_t_m4n5o6_idx'),
        ),
        migrations.AlterUniqueTogether(
            name='canonicalrelationship',
            unique_together={('parent_type', 'parent_id', 'child_type', 'child_id')},
        ),
    ]
