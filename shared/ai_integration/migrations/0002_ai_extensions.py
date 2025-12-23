from django.db import migrations, models
import uuid
import django.db.models.deletion
from django.core.validators import MinValueValidator, MaxValueValidator
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        ('ai_integration', '0001_initial'),
    ]

    operations = [
        migrations.CreateModel(
            name='PromptTemplate',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=200)),
                ('version', models.CharField(default='v1', max_length=50)),
                ('system_prompt', models.TextField(blank=True)),
                ('template', models.TextField()),
                ('purpose', models.CharField(blank=True, max_length=200)),
                ('audience', models.CharField(blank=True, max_length=200)),
                ('task_type', models.CharField(blank=True, max_length=100)),
                ('required_fields', models.JSONField(blank=True, default=list)),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='prompt_templates', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Prompt Template',
                'verbose_name_plural': 'Prompt Templates',
                'unique_together': {('name', 'version')},
            },
        ),
        migrations.CreateModel(
            name='RoutingPolicy',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=200)),
                ('task_type', models.CharField(blank=True, max_length=100)),
                ('data_classification', models.CharField(choices=[('public', 'Public'), ('internal', 'Internal'), ('restricted', 'Restricted/PII'), ('financial', 'Financial')], default='internal', max_length=50)),
                ('primary_provider', models.CharField(choices=[('openai', 'OpenAI (ChatGPT)'), ('anthropic', 'Anthropic (Claude)'), ('google', 'Google (Gemini)'), ('microsoft', 'Microsoft (Copilot)'), ('matlab', 'MathWorks (MATLAB Copilot)'), ('albert', 'Albert AI')], max_length=50)),
                ('primary_model', models.CharField(blank=True, max_length=100)),
                ('backup_provider', models.CharField(blank=True, choices=[('openai', 'OpenAI (ChatGPT)'), ('anthropic', 'Anthropic (Claude)'), ('google', 'Google (Gemini)'), ('microsoft', 'Microsoft (Copilot)'), ('matlab', 'MathWorks (MATLAB Copilot)'), ('albert', 'Albert AI')], max_length=50)),
                ('backup_model', models.CharField(blank=True, max_length=100)),
                ('max_tokens', models.IntegerField(default=4000, validators=[MinValueValidator(1), MaxValueValidator(100000)])),
                ('max_cost', models.DecimalField(decimal_places=6, default=0.0, max_digits=10)),
                ('max_latency_ms', models.IntegerField(default=10000)),
                ('allow_fallback', models.BooleanField(default=True)),
                ('enabled', models.BooleanField(default=True)),
                ('policy_tags', models.JSONField(blank=True, default=list)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.ForeignKey(null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='routing_policies', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'Routing Policy',
                'verbose_name_plural': 'Routing Policies',
            },
        ),
        migrations.CreateModel(
            name='DocumentSource',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=200)),
                ('uri', models.CharField(max_length=500)),
                ('version', models.CharField(default='v1', max_length=50)),
                ('classification', models.CharField(choices=[('public', 'Public'), ('internal', 'Internal'), ('restricted', 'Restricted/PII'), ('financial', 'Financial')], default='internal', max_length=50)),
                ('metadata', models.JSONField(blank=True, default=dict)),
                ('checksum', models.CharField(blank=True, max_length=128)),
                ('active', models.BooleanField(default=True)),
                ('last_indexed_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'verbose_name': 'Document Source',
                'verbose_name_plural': 'Document Sources',
                'unique_together': {('name', 'version')},
            },
        ),
        # Create missing models before adding fields to them
        migrations.CreateModel(
            name='AIAuditLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('provider', models.CharField(choices=[('openai', 'OpenAI (ChatGPT)'), ('anthropic', 'Anthropic (Claude)'), ('google', 'Google (Gemini)'), ('microsoft', 'Microsoft (Copilot)'), ('matlab', 'MathWorks (MATLAB Copilot)'), ('albert', 'Albert AI')], max_length=50)),
                ('operation_type', models.CharField(choices=[('chat', 'Chat'), ('completion', 'Completion'), ('embedding', 'Embedding'), ('moderation', 'Moderation')], max_length=50)),
                ('workflow_id', models.UUIDField(blank=True, null=True)),
                ('request_hash', models.CharField(max_length=64)),
                ('request_tokens', models.IntegerField(default=0)),
                ('response_hash', models.CharField(blank=True, max_length=64)),
                ('response_tokens', models.IntegerField(default=0)),
                ('total_tokens', models.IntegerField(default=0)),
                ('cost', models.DecimalField(decimal_places=6, default=0.0, max_digits=10)),
                ('duration_ms', models.IntegerField(default=0)),
                ('success', models.BooleanField(default=True)),
                ('error_message', models.TextField(blank=True)),
                ('ip_address', models.GenericIPAddressField(blank=True, null=True)),
                ('user_agent', models.TextField(blank=True)),
                ('consent_checked', models.BooleanField(default=False)),
                ('consent_types', models.JSONField(blank=True, default=list)),
                ('data_minimized', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='ai_audit_logs', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'AI Audit Log',
                'verbose_name_plural': 'AI Audit Logs',
                'ordering': ['-created_at'],
            },
        ),
        migrations.CreateModel(
            name='AIWorkflow',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=200)),
                ('description', models.TextField(blank=True)),
                ('provider', models.CharField(choices=[('openai', 'OpenAI (ChatGPT)'), ('anthropic', 'Anthropic (Claude)'), ('google', 'Google (Gemini)'), ('microsoft', 'Microsoft (Copilot)'), ('matlab', 'MathWorks (MATLAB Copilot)'), ('albert', 'Albert AI')], max_length=50)),
                ('model', models.CharField(blank=True, max_length=100)),
                ('prompt_template', models.TextField()),
                ('system_prompt', models.TextField(blank=True)),
                ('parameters', models.JSONField(blank=True, default=dict)),
                ('required_consents', models.JSONField(blank=True, default=list)),
                ('required_permissions', models.JSONField(blank=True, default=list)),
                ('enabled', models.BooleanField(default=True)),
                ('is_public', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('execution_count', models.IntegerField(default=0)),
                ('last_executed_at', models.DateTimeField(blank=True, null=True)),
                ('created_by', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='created_workflows', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'AI Workflow',
                'verbose_name_plural': 'AI Workflows',
                'ordering': ['name'],
            },
        ),
        migrations.CreateModel(
            name='AIWorkflowExecution',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('input_data', models.JSONField(default=dict)),
                ('output_data', models.JSONField(blank=True, default=dict)),
                ('status', models.CharField(choices=[('pending', 'Pending'), ('running', 'Running'), ('completed', 'Completed'), ('failed', 'Failed'), ('cancelled', 'Cancelled')], default='pending', max_length=20)),
                ('error_message', models.TextField(blank=True)),
                ('duration_ms', models.IntegerField(default=0)),
                ('started_at', models.DateTimeField(auto_now_add=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('audit_log', models.OneToOneField(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, to='ai_integration.aiauditlog')),
                ('workflow', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='executions', to='ai_integration.aiworkflow')),
                ('user', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='workflow_executions', to=settings.AUTH_USER_MODEL)),
            ],
            options={
                'verbose_name': 'AI Workflow Execution',
                'verbose_name_plural': 'AI Workflow Executions',
                'ordering': ['-started_at'],
            },
        ),
        migrations.AddField(
            model_name='aiauditlog',
            name='audience',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='aiauditlog',
            name='citations',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='aiauditlog',
            name='decision',
            field=models.CharField(choices=[('approved', 'Approved'), ('blocked', 'Blocked'), ('pending', 'Pending')], default='approved', max_length=30),
        ),
        migrations.AddField(
            model_name='aiauditlog',
            name='model_version',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='aiauditlog',
            name='policy_tags',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='aiauditlog',
            name='purpose',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='aiauditlog',
            name='request_prompt_version',
            field=models.CharField(blank=True, max_length=50),
        ),
        migrations.AddField(
            model_name='aiauditlog',
            name='workflow_name',
            field=models.CharField(blank=True, max_length=200),
        ),
        migrations.AddField(
            model_name='aiworkflow',
            name='approval_required',
            field=models.BooleanField(default=False),
        ),
        migrations.AddField(
            model_name='aiworkflow',
            name='data_classification',
            field=models.CharField(choices=[('public', 'Public'), ('internal', 'Internal'), ('restricted', 'Restricted/PII'), ('financial', 'Financial')], default='internal', max_length=50),
        ),
        migrations.AddField(
            model_name='aiworkflow',
            name='prompt_version',
            field=models.CharField(default='v1', max_length=50),
        ),
        migrations.AddField(
            model_name='aiworkflow',
            name='task_type',
            field=models.CharField(blank=True, max_length=100),
        ),
        migrations.AddField(
            model_name='aiworkflowexecution',
            name='citations',
            field=models.JSONField(blank=True, default=list),
        ),
        migrations.AddField(
            model_name='aiworkflowexecution',
            name='routing_decision',
            field=models.JSONField(blank=True, default=dict),
        ),
    ]
