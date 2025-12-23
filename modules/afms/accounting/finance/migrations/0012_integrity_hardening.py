# Generated migration for Finance Integrity and Performance Hardening
# Creates tables for:
# - High-performance journal headers and lines
# - Pre-aggregated period balances
# - Account and party balances
# - Balance update queue
# - Idempotency key tracking
# - Exception queue

from django.db import migrations, models
import django.db.models.deletion
import uuid
from decimal import Decimal


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0011_afms_first_architecture'),  # Adjust based on actual dependency
    ]

    operations = [
        # Journal Header - Optimized for high throughput
        migrations.CreateModel(
            name='JournalHeader',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('entry_number', models.CharField(db_index=True, max_length=50, unique=True)),
                ('journal_type', models.CharField(choices=[
                    ('general', 'General Journal'),
                    ('sales', 'Sales Journal'),
                    ('receipt', 'Cash Receipts'),
                    ('purchase', 'Purchase Journal'),
                    ('payment', 'Cash Payments'),
                    ('adjustment', 'Adjusting Entry'),
                    ('reversal', 'Reversal Entry'),
                    ('closing', 'Closing Entry'),
                    ('opening', 'Opening Entry'),
                ], max_length=20)),
                ('posting_date', models.DateField(db_index=True)),
                ('accounting_period', models.CharField(db_index=True, max_length=7)),
                ('fiscal_year', models.IntegerField(db_index=True)),
                ('company_id', models.UUIDField(db_index=True)),
                ('project_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('county_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('description', models.TextField()),
                ('reference', models.CharField(blank=True, max_length=100)),
                ('total_debit', models.DecimalField(decimal_places=2, max_digits=18)),
                ('total_credit', models.DecimalField(decimal_places=2, max_digits=18)),
                ('line_count', models.IntegerField(default=0)),
                ('status', models.CharField(choices=[
                    ('draft', 'Draft'),
                    ('pending_approval', 'Pending Approval'),
                    ('posted', 'Posted'),
                    ('reversed', 'Reversed'),
                ], db_index=True, default='draft', max_length=20)),
                ('source_document_type', models.CharField(blank=True, db_index=True, max_length=50)),
                ('source_document_id', models.CharField(blank=True, db_index=True, max_length=100)),
                ('reversal_of_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('is_reversed', models.BooleanField(db_index=True, default=False)),
                ('reversed_by_id', models.UUIDField(blank=True, null=True)),
                ('reversal_reason', models.CharField(blank=True, max_length=100)),
                ('correlation_data', models.JSONField(default=dict)),
                ('idempotency_key', models.CharField(blank=True, db_index=True, max_length=100, null=True, unique=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('created_by', models.UUIDField(db_index=True)),
                ('posted_at', models.DateTimeField(blank=True, db_index=True, null=True)),
                ('posted_by', models.UUIDField(blank=True, null=True)),
                ('is_locked', models.BooleanField(default=False)),
                ('locked_at', models.DateTimeField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_journal_headers',
                'ordering': ['-posting_date', '-entry_number'],
            },
        ),
        
        # Journal Line
        migrations.CreateModel(
            name='JournalLine',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('line_number', models.IntegerField()),
                ('account_id', models.UUIDField(db_index=True)),
                ('account_code', models.CharField(db_index=True, max_length=20)),
                ('account_name', models.CharField(max_length=200)),
                ('debit_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('credit_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('description', models.CharField(blank=True, max_length=500)),
                ('reference', models.CharField(blank=True, max_length=100)),
                ('party_type', models.CharField(blank=True, db_index=True, max_length=20)),
                ('party_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('project_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('county_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('locality_id', models.UUIDField(blank=True, null=True)),
                ('cost_center_id', models.UUIDField(blank=True, null=True)),
                ('dimension_values', models.JSONField(default=dict)),
                ('posting_date', models.DateField(db_index=True)),
                ('accounting_period', models.CharField(db_index=True, max_length=7)),
                ('company_id', models.UUIDField(db_index=True)),
                ('journal', models.ForeignKey(
                    on_delete=django.db.models.deletion.PROTECT,
                    related_name='lines',
                    to='finance.journalheader',
                    db_index=True,
                )),
            ],
            options={
                'db_table': 'afms_journal_lines',
                'ordering': ['journal', 'line_number'],
            },
        ),
        
        # Period Balance - Pre-aggregated for fast reporting
        migrations.CreateModel(
            name='PeriodBalance',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('accounting_period', models.CharField(db_index=True, max_length=7)),
                ('fiscal_year', models.IntegerField(db_index=True)),
                ('account_id', models.UUIDField(db_index=True)),
                ('account_code', models.CharField(db_index=True, max_length=20)),
                ('company_id', models.UUIDField(db_index=True)),
                ('project_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('county_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('opening_debit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('opening_credit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('period_debit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('period_credit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('closing_debit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('closing_credit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('debit_count', models.IntegerField(default=0)),
                ('credit_count', models.IntegerField(default=0)),
                ('last_journal_id', models.UUIDField(blank=True, null=True)),
                ('last_updated', models.DateTimeField(auto_now=True)),
                ('is_recalculated', models.BooleanField(default=False)),
            ],
            options={
                'db_table': 'afms_period_balances',
                'unique_together': {('accounting_period', 'account_id', 'company_id', 'project_id', 'county_id')},
            },
        ),
        
        # Account Balance - Real-time balance
        migrations.CreateModel(
            name='AccountBalance',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('account_id', models.UUIDField(db_index=True, unique=True)),
                ('account_code', models.CharField(db_index=True, max_length=20)),
                ('company_id', models.UUIDField(db_index=True)),
                ('debit_balance', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('credit_balance', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_debit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_credit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('transaction_count', models.IntegerField(default=0)),
                ('last_transaction_date', models.DateField(blank=True, null=True)),
                ('last_journal_id', models.UUIDField(blank=True, null=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('version', models.IntegerField(default=1)),
            ],
            options={
                'db_table': 'afms_account_balances',
            },
        ),
        
        # Party Balance - AR/AP summary
        migrations.CreateModel(
            name='PartyBalance',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('party_type', models.CharField(choices=[
                    ('customer', 'Customer'),
                    ('vendor', 'Vendor'),
                    ('employee', 'Employee'),
                ], db_index=True, max_length=20)),
                ('party_id', models.UUIDField(db_index=True)),
                ('company_id', models.UUIDField(db_index=True)),
                ('debit_balance', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('credit_balance', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_invoiced', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_received', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_credits', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('invoice_count', models.IntegerField(default=0)),
                ('receipt_count', models.IntegerField(default=0)),
                ('credit_count', models.IntegerField(default=0)),
                ('current_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('overdue_30_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('overdue_60_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('overdue_90_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('overdue_120_plus_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('last_transaction_date', models.DateField(blank=True, null=True)),
                ('last_journal_id', models.UUIDField(blank=True, null=True)),
                ('aging_calculated_at', models.DateTimeField(blank=True, null=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'afms_party_balances',
                'unique_together': {('party_type', 'party_id', 'company_id')},
            },
        ),
        
        # Balance Update Queue - Async processing
        migrations.CreateModel(
            name='BalanceUpdateQueue',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('journal_id', models.UUIDField(db_index=True)),
                ('accounting_period', models.CharField(db_index=True, max_length=7)),
                ('company_id', models.UUIDField(db_index=True)),
                ('status', models.CharField(choices=[
                    ('pending', 'Pending'),
                    ('processing', 'Processing'),
                    ('completed', 'Completed'),
                    ('failed', 'Failed'),
                ], db_index=True, default='pending', max_length=20)),
                ('queued_at', models.DateTimeField(auto_now_add=True)),
                ('started_at', models.DateTimeField(blank=True, null=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('attempt_count', models.IntegerField(default=0)),
                ('last_error', models.TextField(blank=True)),
            ],
            options={
                'db_table': 'afms_balance_update_queue',
            },
        ),
        
        # Idempotency Keys
        migrations.CreateModel(
            name='IdempotencyKey',
            fields=[
                ('key_hash', models.CharField(max_length=64, primary_key=True, serialize=False)),
                ('original_request_id', models.UUIDField()),
                ('response_data', models.JSONField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('expires_at', models.DateTimeField(db_index=True)),
            ],
            options={
                'db_table': 'afms_idempotency_keys',
            },
        ),
        
        # Exception Queue
        migrations.CreateModel(
            name='IntegrityException',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('exception_type', models.CharField(choices=[
                    ('duplicate', 'Duplicate Detected'),
                    ('mismatch', 'Amount Mismatch'),
                    ('high_value', 'High Value Review'),
                    ('policy_violation', 'Policy Violation'),
                    ('reconciliation', 'Reconciliation Exception'),
                ], db_index=True, max_length=50)),
                ('priority', models.CharField(choices=[
                    ('critical', 'Critical'),
                    ('high', 'High'),
                    ('medium', 'Medium'),
                    ('low', 'Low'),
                ], db_index=True, default='medium', max_length=20)),
                ('status', models.CharField(choices=[
                    ('pending', 'Pending Review'),
                    ('in_review', 'In Review'),
                    ('resolved', 'Resolved'),
                    ('escalated', 'Escalated'),
                ], db_index=True, default='pending', max_length=20)),
                ('entity_type', models.CharField(db_index=True, max_length=50)),
                ('entity_id', models.CharField(db_index=True, max_length=100)),
                ('details', models.JSONField(default=dict)),
                ('matches', models.JSONField(default=list)),
                ('created_at', models.DateTimeField(auto_now_add=True, db_index=True)),
                ('assigned_to', models.UUIDField(blank=True, null=True)),
                ('assigned_at', models.DateTimeField(blank=True, null=True)),
                ('resolved_at', models.DateTimeField(blank=True, null=True)),
                ('resolved_by', models.UUIDField(blank=True, null=True)),
                ('resolution', models.CharField(blank=True, max_length=50)),
                ('resolution_notes', models.TextField(blank=True)),
            ],
            options={
                'db_table': 'afms_integrity_exceptions',
                'ordering': ['-created_at'],
            },
        ),
        
        # Control Validation Log
        migrations.CreateModel(
            name='ControlValidationLog',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('control_id', models.CharField(db_index=True, max_length=20)),
                ('control_name', models.CharField(max_length=100)),
                ('execution_date', models.DateField(db_index=True)),
                ('status', models.CharField(choices=[
                    ('passed', 'Passed'),
                    ('failed', 'Failed'),
                    ('warning', 'Warning'),
                    ('skipped', 'Skipped'),
                ], max_length=20)),
                ('items_checked', models.IntegerField(default=0)),
                ('failures_found', models.IntegerField(default=0)),
                ('execution_time_ms', models.IntegerField(default=0)),
                ('metadata', models.JSONField(default=dict)),
                ('executed_at', models.DateTimeField(auto_now_add=True)),
            ],
            options={
                'db_table': 'afms_control_validation_log',
            },
        ),
        
        # Add indexes
        migrations.AddIndex(
            model_name='journalheader',
            index=models.Index(
                fields=['accounting_period', 'status'],
                name='idx_journal_period_status',
            ),
        ),
        migrations.AddIndex(
            model_name='journalheader',
            index=models.Index(
                fields=['company_id', 'posting_date'],
                name='idx_journal_company_date',
            ),
        ),
        migrations.AddIndex(
            model_name='journalheader',
            index=models.Index(
                fields=['source_document_type', 'source_document_id'],
                name='idx_journal_source_doc',
            ),
        ),
        migrations.AddIndex(
            model_name='journalline',
            index=models.Index(
                fields=['account_id', 'posting_date'],
                name='idx_jline_account_date',
            ),
        ),
        migrations.AddIndex(
            model_name='journalline',
            index=models.Index(
                fields=['party_type', 'party_id', 'posting_date'],
                name='idx_jline_party_date',
            ),
        ),
        migrations.AddIndex(
            model_name='journalline',
            index=models.Index(
                fields=['accounting_period', 'account_id'],
                name='idx_jline_period_account',
            ),
        ),
        migrations.AddIndex(
            model_name='periodbalance',
            index=models.Index(
                fields=['accounting_period', 'company_id'],
                name='idx_period_bal_period_co',
            ),
        ),
        migrations.AddIndex(
            model_name='balanceupdatequeue',
            index=models.Index(
                fields=['status', 'queued_at'],
                name='idx_bal_queue_status',
            ),
        ),
        migrations.AddIndex(
            model_name='integrityexception',
            index=models.Index(
                fields=['status', 'priority', 'created_at'],
                name='idx_exception_status_pri',
            ),
        ),
        
        # Add constraints
        migrations.AddConstraint(
            model_name='journalheader',
            constraint=models.CheckConstraint(
                check=models.Q(total_debit=models.F('total_credit')),
                name='journal_must_balance',
            ),
        ),
    ]









