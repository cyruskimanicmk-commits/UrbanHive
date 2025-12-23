# Generated manually for AI Delegation and Approval models

from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='AITaskCatalog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=200)),
                ('description', models.TextField()),
                ('tier', models.CharField(choices=[('tier_1', 'Tier 1 - Safe (Auto-run)'), ('tier_2', 'Tier 2 - Operational (User Confirm)'), ('tier_3', 'Tier 3 - High Risk (Admin Approve)')], max_length=10)),
                ('required_permissions', models.JSONField(blank=True, default=list)),
                ('enabled', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'AI Task Catalog',
                'verbose_name_plural': 'AI Task Catalogs',
                'ordering': ['tier', 'name'],
            },
        ),
        migrations.CreateModel(
            name='DelegationPolicy',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('module', models.CharField(max_length=100)),
                ('enabled', models.BooleanField(default=False)),
                ('allowed_tiers', models.JSONField(blank=True, default=list)),
                ('scope_constraints', models.JSONField(blank=True, default=dict)),
                ('business_unit_constraints', models.JSONField(blank=True, default=dict)),
                ('effective_from', models.DateTimeField()),
                ('effective_to', models.DateTimeField(blank=True, null=True)),
                ('version', models.IntegerField(default=1)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('approved_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='approved_delegations', to='auth.user')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='delegation_policies', to='auth.user')),
            ],
            options={
                'verbose_name': 'Delegation Policy',
                'verbose_name_plural': 'Delegation Policies',
                'unique_together': {('user', 'module', 'version')},
                'ordering': ['-version'],
            },
        ),
        migrations.CreateModel(
            name='ProposedAction',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('action_type', models.CharField(max_length=100)),
                ('description', models.TextField()),
                ('proposed_changes', models.JSONField(blank=True, default=dict)),
                ('policy_rules_triggered', models.JSONField(blank=True, default=list)),
                ('evidence_attachments', models.JSONField(blank=True, default=list)),
                ('status', models.CharField(choices=[('draft', 'Draft'), ('submitted', 'Submitted'), ('approved', 'Approved'), ('rejected', 'Rejected'), ('executed', 'Executed')], default='draft', max_length=20)),
                ('tier', models.CharField(choices=[('tier_1', 'Tier 1 - Safe (Auto-run)'), ('tier_2', 'Tier 2 - Operational (User Confirm)'), ('tier_3', 'Tier 3 - High Risk (Admin Approve)')], max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('delegation_policy', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='ai_integration.delegationpolicy')),
                ('task_catalog', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='ai_integration.aitaskcatalog')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='proposed_actions', to='auth.user')),
            ],
            options={
                'verbose_name': 'Proposed Action',
                'verbose_name_plural': 'Proposed Actions',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='Approval',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('approval_type', models.CharField(choices=[('user_confirm', 'User Confirmation'), ('admin_approve', 'Admin Approval'), ('dual_admin', 'Dual Admin Approval')], max_length=20)),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('approved', 'Approved'), ('rejected', 'Rejected')], default='pending', max_length=20)),
                ('reason', models.TextField(blank=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('approver', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='approvals', to='auth.user')),
                ('proposed_action', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='approvals', to='ai_integration.proposedaction')),
            ],
            options={
                'verbose_name': 'Approval',
                'verbose_name_plural': 'Approvals',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AIActionLedger',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('action_executed', models.BooleanField(default=False)),
                ('execution_timestamp', models.DateTimeField(blank=True, null=True)),
                ('api_calls_made', models.JSONField(blank=True, default=list)),
                ('before_values', models.JSONField(blank=True, default=dict)),
                ('after_values', models.JSONField(blank=True, default=dict)),
                ('error_message', models.TextField(blank=True)),
                ('immutable_hash', models.CharField(max_length=64)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('approval', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='ai_integration.approval')),
                ('proposed_action', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, to='ai_integration.proposedaction')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='ai_action_ledgers', to='auth.user')),
            ],
            options={
                'verbose_name': 'AI Action Ledger',
                'verbose_name_plural': 'AI Action Ledgers',
                'ordering': ['-created_at'],
            },
        ),
    ]
