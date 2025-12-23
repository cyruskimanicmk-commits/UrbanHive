"""
AFMS-First Finance Architecture Migration

This migration adds:
- Subledger models (customer and vendor)
- Cashbook models with statement lines
- Period framework (fiscal years, accounting periods, close checklist)
- Inventory register and cost ledger
- Procurement models
- Commission and payroll models
- Enhanced reconciliation and matching

Run: python manage_afms.py migrate
"""

from django.db import migrations, models
import django.db.models.deletion
import django.core.validators
from decimal import Decimal
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ('finance', '0010_deal_listing_plot'),
    ]

    operations = [
        # ====================================================================
        # SUBLEDGER MODELS
        # ====================================================================
        
        migrations.CreateModel(
            name='SubledgerAccount',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('party_id', models.UUIDField(db_index=True, unique=True)),
                ('party_type', models.CharField(choices=[('customer', 'Customer (Accounts Receivable)'), ('vendor', 'Vendor (Accounts Payable)')], max_length=20)),
                ('account_number', models.CharField(db_index=True, max_length=50, unique=True)),
                ('account_name', models.CharField(max_length=255)),
                ('email', models.EmailField(blank=True, max_length=254)),
                ('phone', models.CharField(blank=True, max_length=20)),
                ('address_line1', models.CharField(blank=True, max_length=255)),
                ('address_line2', models.CharField(blank=True, max_length=255)),
                ('city', models.CharField(blank=True, max_length=100)),
                ('postal_code', models.CharField(blank=True, max_length=20)),
                ('kra_pin', models.CharField(blank=True, db_index=True, max_length=20)),
                ('gl_control_account_id', models.UUIDField(blank=True, null=True)),
                ('is_active', models.BooleanField(default=True)),
                ('credit_limit', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=15, validators=[django.core.validators.MinValueValidator(Decimal('0'))])),
                ('balance', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=15)),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_subledger_accounts',
            },
        ),
        
        migrations.CreateModel(
            name='SubledgerEntry',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('entry_number', models.CharField(db_index=True, max_length=50, unique=True)),
                ('entry_type', models.CharField(choices=[
                    ('invoice', 'Invoice'), ('credit_note', 'Credit Note'), ('receipt', 'Receipt'),
                    ('payment', 'Payment'), ('refund', 'Refund'), ('adjustment', 'Adjustment'),
                    ('allocation', 'Allocation'), ('write_off', 'Write Off'), ('opening', 'Opening Balance')
                ], max_length=20)),
                ('transaction_date', models.DateTimeField()),
                ('debit_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=15, validators=[django.core.validators.MinValueValidator(Decimal('0'))])),
                ('credit_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=15, validators=[django.core.validators.MinValueValidator(Decimal('0'))])),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('description', models.TextField()),
                ('source_document_type', models.CharField(blank=True, max_length=50)),
                ('source_document_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('source_document_number', models.CharField(blank=True, db_index=True, max_length=50)),
                ('journal_entry_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('journal_line_id', models.UUIDField(blank=True, null=True)),
                ('deal_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('schedule_line_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('accounting_period', models.CharField(db_index=True, max_length=7)),
                ('is_posted', models.BooleanField(default=False)),
                ('posted_at', models.DateTimeField(blank=True, null=True)),
                ('posted_by', models.UUIDField(blank=True, null=True)),
                ('is_cleared', models.BooleanField(default=False)),
                ('cleared_at', models.DateTimeField(blank=True, null=True)),
                ('cleared_by_entry_id', models.UUIDField(blank=True, null=True)),
                ('is_reversal', models.BooleanField(default=False)),
                ('reversed_entry_id', models.UUIDField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
                ('subledger_account', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='entries', to='finance.subledgeraccount')),
            ],
            options={
                'db_table': 'afms_subledger_entries',
                'ordering': ['-transaction_date', '-created_at'],
            },
        ),
        
        # ====================================================================
        # CASHBOOK MODELS
        # ====================================================================
        
        migrations.CreateModel(
            name='Cashbook',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('book_code', models.CharField(db_index=True, max_length=20, unique=True)),
                ('book_name', models.CharField(max_length=255)),
                ('book_type', models.CharField(choices=[
                    ('bank', 'Bank Account'), ('mpesa', 'M-Pesa'),
                    ('mobile_money', 'Other Mobile Money'), ('gateway', 'Payment Gateway'),
                    ('petty_cash', 'Petty Cash')
                ], max_length=20)),
                ('bank_name', models.CharField(blank=True, max_length=100)),
                ('bank_code', models.CharField(blank=True, max_length=20)),
                ('branch_name', models.CharField(blank=True, max_length=100)),
                ('branch_code', models.CharField(blank=True, max_length=20)),
                ('account_number', models.CharField(blank=True, db_index=True, max_length=50)),
                ('swift_code', models.CharField(blank=True, max_length=20)),
                ('mpesa_shortcode', models.CharField(blank=True, db_index=True, max_length=20)),
                ('mpesa_type', models.CharField(blank=True, max_length=20)),
                ('gateway_provider', models.CharField(blank=True, max_length=50)),
                ('gateway_account_id', models.CharField(blank=True, max_length=100)),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('gl_account_id', models.UUIDField(blank=True, null=True)),
                ('book_balance', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('last_statement_balance', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('last_statement_date', models.DateField(blank=True, null=True)),
                ('status', models.CharField(choices=[('active', 'Active'), ('suspended', 'Suspended'), ('closed', 'Closed')], default='active', max_length=20)),
                ('connector_version', models.CharField(default='v1', max_length=20)),
                ('last_sync_at', models.DateTimeField(blank=True, null=True)),
                ('sync_enabled', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_cashbooks',
            },
        ),
        
        migrations.CreateModel(
            name='StatementLine',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('external_reference', models.CharField(db_index=True, max_length=100)),
                ('external_transaction_id', models.CharField(db_index=True, max_length=100)),
                ('transaction_date', models.DateTimeField()),
                ('value_date', models.DateField()),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('fee_amount', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=15)),
                ('net_amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('description', models.TextField()),
                ('transaction_type', models.CharField(blank=True, max_length=50)),
                ('counterparty_name', models.CharField(blank=True, max_length=255)),
                ('counterparty_phone', models.CharField(blank=True, db_index=True, max_length=20)),
                ('counterparty_account', models.CharField(blank=True, max_length=50)),
                ('counterparty_reference', models.CharField(blank=True, db_index=True, max_length=100)),
                ('raw_payload', models.JSONField(default=dict)),
                ('raw_payload_hash', models.CharField(db_index=True, max_length=64)),
                ('connector_version', models.CharField(default='v1', max_length=20)),
                ('processor_version', models.CharField(default='v1', max_length=20)),
                ('imported_at', models.DateTimeField(auto_now_add=True)),
                ('settlement_batch_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('settled_at', models.DateTimeField(blank=True, null=True)),
                ('status', models.CharField(choices=[
                    ('pending', 'Pending'), ('matched', 'Matched'),
                    ('partially_matched', 'Partially Matched'), ('exception', 'Exception'),
                    ('written_off', 'Written Off')
                ], default='pending', max_length=20)),
                ('matched_schedule_line_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('matched_invoice_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('matched_receipt_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('matched_cashbook_entry_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('match_confidence', models.DecimalField(blank=True, decimal_places=2, max_digits=5, null=True)),
                ('match_method', models.CharField(blank=True, max_length=50)),
                ('match_reasons', models.JSONField(default=list)),
                ('requires_approval', models.BooleanField(default=False)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('approved_by', models.UUIDField(blank=True, null=True)),
                ('approval_step_up', models.BooleanField(default=False)),
                ('exception_reason', models.CharField(blank=True, max_length=255)),
                ('exception_notes', models.TextField(blank=True)),
                ('exception_escalated_at', models.DateTimeField(blank=True, null=True)),
                ('exception_resolved_at', models.DateTimeField(blank=True, null=True)),
                ('exception_resolved_by', models.UUIDField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('cashbook', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='statement_lines', to='finance.cashbook')),
            ],
            options={
                'db_table': 'afms_statement_lines',
                'ordering': ['-transaction_date'],
            },
        ),
        
        # ====================================================================
        # PERIOD FRAMEWORK
        # ====================================================================
        
        migrations.CreateModel(
            name='FiscalYear',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('year_code', models.CharField(db_index=True, max_length=10, unique=True)),
                ('year_number', models.PositiveIntegerField(unique=True)),
                ('start_date', models.DateField()),
                ('end_date', models.DateField()),
                ('status', models.CharField(choices=[
                    ('future', 'Future'), ('current', 'Current'),
                    ('closed', 'Closed'), ('locked', 'Locked')
                ], default='future', max_length=20)),
                ('closed_at', models.DateTimeField(blank=True, null=True)),
                ('closed_by', models.UUIDField(blank=True, null=True)),
                ('locked_at', models.DateTimeField(blank=True, null=True)),
                ('locked_by', models.UUIDField(blank=True, null=True)),
                ('opening_balances_posted', models.BooleanField(default=False)),
                ('opening_balances_journal_id', models.UUIDField(blank=True, null=True)),
                ('retained_earnings_transferred', models.BooleanField(default=False)),
                ('retained_earnings_journal_id', models.UUIDField(blank=True, null=True)),
                ('audit_complete', models.BooleanField(default=False)),
                ('audit_notes', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_fiscal_years',
                'ordering': ['-year_number'],
            },
        ),
        
        migrations.CreateModel(
            name='AccountingPeriod',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('period_code', models.CharField(db_index=True, max_length=7, unique=True)),
                ('period_number', models.PositiveSmallIntegerField(validators=[django.core.validators.MinValueValidator(1), django.core.validators.MaxValueValidator(12)])),
                ('start_date', models.DateField()),
                ('end_date', models.DateField()),
                ('status', models.CharField(choices=[
                    ('future', 'Future (Not Yet Open)'), ('open', 'Open for Posting'),
                    ('soft_close', 'Soft Close (Pending Review)'), ('hard_close', 'Hard Close (Locked)')
                ], default='future', max_length=20)),
                ('opened_at', models.DateTimeField(blank=True, null=True)),
                ('opened_by', models.UUIDField(blank=True, null=True)),
                ('soft_closed_at', models.DateTimeField(blank=True, null=True)),
                ('soft_closed_by', models.UUIDField(blank=True, null=True)),
                ('soft_close_checklist_complete', models.BooleanField(default=False)),
                ('hard_closed_at', models.DateTimeField(blank=True, null=True)),
                ('hard_closed_by', models.UUIDField(blank=True, null=True)),
                ('close_notes', models.TextField(blank=True)),
                ('closing_journal_id', models.UUIDField(blank=True, null=True)),
                ('carry_forward_complete', models.BooleanField(default=False)),
                ('carry_forward_journal_id', models.UUIDField(blank=True, null=True)),
                ('override_count', models.PositiveIntegerField(default=0)),
                ('last_override_at', models.DateTimeField(blank=True, null=True)),
                ('last_override_by', models.UUIDField(blank=True, null=True)),
                ('last_override_reason', models.TextField(blank=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('fiscal_year', models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name='periods', to='finance.fiscalyear')),
            ],
            options={
                'db_table': 'afms_accounting_periods',
                'ordering': ['-period_code'],
            },
        ),
        
        # ====================================================================
        # INVENTORY AND COST LEDGER
        # ====================================================================
        
        migrations.CreateModel(
            name='CostCode',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('code', models.CharField(db_index=True, max_length=20, unique=True)),
                ('name', models.CharField(max_length=255)),
                ('description', models.TextField(blank=True)),
                ('category', models.CharField(choices=[
                    ('land_acquisition', 'Land Acquisition'), ('survey', 'Survey & Planning'),
                    ('legal', 'Legal & Compliance'), ('infrastructure', 'Infrastructure Development'),
                    ('marketing', 'Marketing & Sales'), ('administration', 'Administration'),
                    ('finance', 'Finance Costs'), ('other', 'Other Costs')
                ], max_length=50)),
                ('level', models.PositiveSmallIntegerField(default=1)),
                ('is_capitalizable', models.BooleanField(default=True)),
                ('capitalize_percentage', models.DecimalField(decimal_places=2, default=Decimal('100.00'), max_digits=5)),
                ('expense_account_id', models.UUIDField(blank=True, null=True)),
                ('inventory_account_id', models.UUIDField(blank=True, null=True)),
                ('cogs_account_id', models.UUIDField(blank=True, null=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('parent_code', models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='children', to='finance.costcode')),
            ],
            options={
                'db_table': 'afms_cost_codes',
                'ordering': ['code'],
            },
        ),
        
        migrations.CreateModel(
            name='InventoryRegister',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('county_id', models.UUIDField(db_index=True)),
                ('county_name', models.CharField(max_length=100)),
                ('locality_id', models.UUIDField(db_index=True)),
                ('locality_name', models.CharField(max_length=100)),
                ('parcel_id', models.UUIDField(db_index=True)),
                ('parcel_name', models.CharField(max_length=100)),
                ('project_id', models.UUIDField(db_index=True)),
                ('project_name', models.CharField(max_length=100)),
                ('plot_id', models.UUIDField(db_index=True, unique=True)),
                ('plot_number', models.CharField(max_length=50)),
                ('size_sqm', models.DecimalField(blank=True, decimal_places=2, max_digits=15, null=True)),
                ('plot_type', models.CharField(blank=True, max_length=50)),
                ('acquisition_cost', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('development_cost', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('other_capitalized_cost', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_cost', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('list_price', models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ('selling_price', models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ('status', models.CharField(choices=[
                    ('active', 'Active (In Inventory)'), ('reserved', 'Reserved'),
                    ('sold', 'Sold'), ('written_off', 'Written Off')
                ], default='active', max_length=20)),
                ('deal_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('customer_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('derecognized_at', models.DateTimeField(blank=True, null=True)),
                ('derecognition_journal_id', models.UUIDField(blank=True, null=True)),
                ('transfer_document_pack_id', models.UUIDField(blank=True, null=True)),
                ('cost_of_sales_amount', models.DecimalField(blank=True, decimal_places=2, max_digits=18, null=True)),
                ('cost_of_sales_journal_id', models.UUIDField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_inventory_register',
            },
        ),
        
        # ====================================================================
        # COMMISSION AND PAYROLL
        # ====================================================================
        
        migrations.CreateModel(
            name='CommissionScheme',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('scheme_code', models.CharField(db_index=True, max_length=50, unique=True)),
                ('scheme_name', models.CharField(max_length=255)),
                ('description', models.TextField(blank=True)),
                ('effective_from', models.DateField()),
                ('effective_to', models.DateField(blank=True, null=True)),
                ('base_rate', models.DecimalField(decimal_places=4, max_digits=5, validators=[
                    django.core.validators.MinValueValidator(Decimal('0')),
                    django.core.validators.MaxValueValidator(Decimal('1'))
                ])),
                ('tier_rates', models.JSONField(default=list)),
                ('clawback_enabled', models.BooleanField(default=True)),
                ('clawback_period_days', models.PositiveIntegerField(default=90)),
                ('clawback_rate', models.DecimalField(decimal_places=4, default=Decimal('1.0'), max_digits=5)),
                ('payment_frequency', models.CharField(default='monthly', max_length=20)),
                ('minimum_payout', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=15)),
                ('is_active', models.BooleanField(default=True)),
                ('approved_by_id', models.UUIDField(blank=True, null=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('created_by', models.UUIDField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_commission_schemes',
                'ordering': ['-effective_from'],
            },
        ),
        
        migrations.CreateModel(
            name='PayrollPeriod',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('period_code', models.CharField(db_index=True, max_length=10, unique=True)),
                ('period_start', models.DateField()),
                ('period_end', models.DateField()),
                ('payment_date', models.DateField()),
                ('status', models.CharField(choices=[
                    ('open', 'Open'), ('processing', 'Processing'),
                    ('approved', 'Approved'), ('posted', 'Posted'), ('closed', 'Closed')
                ], default='open', max_length=20)),
                ('total_gross', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_deductions', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_net', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('total_employer_contributions', models.DecimalField(decimal_places=2, default=Decimal('0'), max_digits=18)),
                ('employee_count', models.PositiveIntegerField(default=0)),
                ('journal_entry_id', models.UUIDField(blank=True, null=True)),
                ('approved_by_id', models.UUIDField(blank=True, null=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'afms_payroll_periods',
                'ordering': ['-period_start'],
            },
        ),
        
        # ====================================================================
        # INDEXES
        # ====================================================================
        
        migrations.AddIndex(
            model_name='subledgeraccount',
            index=models.Index(fields=['party_id'], name='afms_subled_party_i_idx'),
        ),
        migrations.AddIndex(
            model_name='subledgeraccount',
            index=models.Index(fields=['party_type'], name='afms_subled_party_t_idx'),
        ),
        migrations.AddIndex(
            model_name='statementline',
            index=models.Index(fields=['status'], name='afms_stmt_status_idx'),
        ),
        migrations.AddIndex(
            model_name='statementline',
            index=models.Index(fields=['cashbook', 'transaction_date'], name='afms_stmt_cb_date_idx'),
        ),
        migrations.AddIndex(
            model_name='inventoryregister',
            index=models.Index(fields=['status'], name='afms_inv_status_idx'),
        ),
        migrations.AddIndex(
            model_name='inventoryregister',
            index=models.Index(fields=['project_id'], name='afms_inv_project_idx'),
        ),
        
        # Unique constraint for statement lines
        migrations.AddConstraint(
            model_name='statementline',
            constraint=models.UniqueConstraint(fields=['cashbook', 'external_transaction_id'], name='unique_stmt_line_per_cb'),
        ),
    ]









