# AFMS Finance - Reconciliation Migrations
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Initial migration for the reconciliation module.

Creates:
- InboundTransactionVault (immutable transaction storage)
- InboundTransactionAudit (access audit logs)
- MatchingRuleSet and MatchingRule (configurable matching)
- ReconciliationRun and ReconciliationMatch (matching process)
- PaymentClaim and ClaimEvidence (claim workflow)
- TransactionCorrection (reversals and adjustments)
- DealPaymentSchedule and Line (schedule tracking)
"""

from decimal import Decimal
from django.db import migrations, models
import django.contrib.postgres.fields
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        # Inbound Transaction Vault (Immutable)
        migrations.CreateModel(
            name='InboundTransactionVault',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('provider_code', models.CharField(
                    choices=[
                        ('mpesa', 'M-Pesa'),
                        ('mpesa_paybill', 'M-Pesa Paybill'),
                        ('mpesa_till', 'M-Pesa Till'),
                        ('kcb', 'KCB Bank'),
                        ('equity', 'Equity Bank'),
                        ('coop', 'Cooperative Bank'),
                        ('stanbic', 'Stanbic Bank'),
                        ('ncba', 'NCBA Bank'),
                        ('dtb', 'Diamond Trust Bank'),
                        ('absa', 'Absa Bank'),
                        ('sacco', 'SACCO'),
                        ('paystack', 'Paystack'),
                        ('dpo', 'DPO Pay'),
                        ('pesapal', 'Pesapal'),
                        ('tingg', 'Tingg'),
                        ('interswitch', 'Interswitch'),
                        ('flutterwave', 'Flutterwave'),
                        ('cash', 'Cash Deposit'),
                        ('cheque', 'Cheque'),
                        ('bank_import', 'Bank Statement Import'),
                    ],
                    db_index=True,
                    max_length=50
                )),
                ('provider_tx_id', models.CharField(db_index=True, max_length=200)),
                ('provider_batch_id', models.CharField(blank=True, max_length=200, null=True)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('fee_amount', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=15)),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('payer_phone', models.CharField(blank=True, max_length=50, null=True)),
                ('payer_phone_hash', models.CharField(blank=True, db_index=True, max_length=64, null=True)),
                ('payer_name', models.CharField(blank=True, max_length=200, null=True)),
                ('payer_account', models.CharField(blank=True, max_length=100, null=True)),
                ('payment_reference', models.CharField(blank=True, db_index=True, max_length=100, null=True)),
                ('extracted_reference', models.CharField(blank=True, db_index=True, max_length=20, null=True)),
                ('narrative', models.TextField(blank=True, null=True)),
                ('raw_payload', models.JSONField()),
                ('raw_payload_hash', models.CharField(max_length=64)),
                ('raw_headers', models.JSONField(blank=True, null=True)),
                ('connector_version', models.CharField(max_length=50)),
                ('processor_version', models.CharField(max_length=50)),
                ('ingestion_pipeline_version', models.CharField(default='1.0.0', max_length=50)),
                ('occurred_at', models.DateTimeField(db_index=True)),
                ('settled_at', models.DateTimeField(blank=True, null=True)),
                ('ingested_at', models.DateTimeField(auto_now_add=True)),
                ('idempotency_key', models.CharField(max_length=200, unique=True)),
                ('processing_status', models.CharField(
                    choices=[
                        ('pending', 'Pending'),
                        ('matched', 'Matched'),
                        ('partially_matched', 'Partially Matched'),
                        ('posted', 'Posted'),
                        ('rejected', 'Rejected'),
                        ('duplicate', 'Duplicate'),
                    ],
                    db_index=True,
                    default='pending',
                    max_length=50
                )),
                ('county_code', models.CharField(blank=True, db_index=True, max_length=10, null=True)),
                ('project_id', models.UUIDField(blank=True, db_index=True, null=True)),
                ('channel', models.CharField(blank=True, db_index=True, max_length=50, null=True)),
            ],
            options={
                'db_table': 'afms_inbound_transaction_vault',
                'ordering': ['-occurred_at'],
            },
        ),
        migrations.AddConstraint(
            model_name='inboundtransactionvault',
            constraint=models.UniqueConstraint(
                fields=('provider_code', 'provider_tx_id'),
                name='uk_provider_tx'
            ),
        ),
        migrations.AddIndex(
            model_name='inboundtransactionvault',
            index=models.Index(fields=['provider_code', 'provider_tx_id'], name='afms_inboun_provide_idx'),
        ),
        migrations.AddIndex(
            model_name='inboundtransactionvault',
            index=models.Index(fields=['payer_phone_hash'], name='afms_inboun_payer_p_idx'),
        ),
        migrations.AddIndex(
            model_name='inboundtransactionvault',
            index=models.Index(fields=['extracted_reference'], name='afms_inboun_extract_idx'),
        ),
        migrations.AddIndex(
            model_name='inboundtransactionvault',
            index=models.Index(fields=['amount'], name='afms_inboun_amount_idx'),
        ),
        migrations.AddIndex(
            model_name='inboundtransactionvault',
            index=models.Index(fields=['occurred_at', 'processing_status'], name='afms_inboun_occurre_idx'),
        ),

        # Inbound Transaction Audit
        migrations.CreateModel(
            name='InboundTransactionAudit',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('transaction', models.ForeignKey(
                    on_delete=models.deletion.PROTECT,
                    related_name='audit_logs',
                    to='reconciliation.inboundtransactionvault'
                )),
                ('action', models.CharField(
                    choices=[
                        ('view', 'View'),
                        ('search', 'Search'),
                        ('match', 'Match'),
                        ('export', 'Export'),
                        ('print', 'Print'),
                    ],
                    max_length=50
                )),
                ('performed_by', models.UUIDField()),
                ('performed_at', models.DateTimeField(auto_now_add=True)),
                ('client_ip', models.GenericIPAddressField(blank=True, null=True)),
                ('user_agent', models.TextField(blank=True, null=True)),
                ('query_context', models.JSONField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_inbound_transaction_audit',
                'ordering': ['-performed_at'],
            },
        ),

        # Matching Rule Set
        migrations.CreateModel(
            name='MatchingRuleSet',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('name', models.CharField(max_length=200)),
                ('version', models.CharField(max_length=50)),
                ('description', models.TextField(blank=True)),
                ('rules_config', models.JSONField(default=dict)),
                ('project_overrides', models.JSONField(default=dict)),
                ('auto_match_confidence', models.DecimalField(decimal_places=2, default=Decimal('0.85'), max_digits=3)),
                ('review_required_confidence', models.DecimalField(decimal_places=2, default=Decimal('0.50'), max_digits=3)),
                ('reject_below_confidence', models.DecimalField(decimal_places=2, default=Decimal('0.20'), max_digits=3)),
                ('high_value_step_up_threshold', models.DecimalField(decimal_places=2, default=Decimal('500000.00'), max_digits=15)),
                ('amount_tolerance_percent', models.DecimalField(decimal_places=2, default=Decimal('1.00'), max_digits=5)),
                ('amount_tolerance_absolute', models.DecimalField(decimal_places=2, default=Decimal('100.00'), max_digits=15)),
                ('date_window_days', models.IntegerField(default=3)),
                ('active_from', models.DateTimeField()),
                ('active_to', models.DateTimeField(blank=True, null=True)),
                ('is_active', models.BooleanField(default=True)),
                ('created_by', models.UUIDField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('approved_by', models.UUIDField(blank=True, null=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_matching_rule_set',
                'ordering': ['-active_from'],
            },
        ),

        # Matching Rule
        migrations.CreateModel(
            name='MatchingRule',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('rule_set', models.ForeignKey(
                    on_delete=models.deletion.CASCADE,
                    related_name='rules',
                    to='reconciliation.matchingruleset'
                )),
                ('name', models.CharField(max_length=200)),
                ('match_type', models.CharField(
                    choices=[
                        ('exact_reference', 'Exact Reference Match'),
                        ('substring_reference', 'Reference in Narrative'),
                        ('phone_amount', 'Phone + Amount Match'),
                        ('amount_only', 'Amount Only'),
                        ('partial_payment', 'Partial Payment'),
                        ('overpayment', 'Overpayment'),
                        ('manual_claim', 'Manual Claim Match'),
                    ],
                    max_length=50
                )),
                ('priority', models.IntegerField(default=1)),
                ('weight', models.IntegerField(default=50)),
                ('conditions', models.JSONField(default=dict)),
                ('auto_match', models.BooleanField(default=False)),
                ('requires_review', models.BooleanField(default=True)),
                ('requires_approval', models.BooleanField(default=False)),
                ('approval_reason_required', models.BooleanField(default=False)),
                ('confidence_boost', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=3)),
                ('is_active', models.BooleanField(default=True)),
            ],
            options={
                'db_table': 'afms_matching_rule',
                'ordering': ['priority', '-weight'],
            },
        ),

        # Reconciliation Run
        migrations.CreateModel(
            name='ReconciliationRun',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('rule_set', models.ForeignKey(
                    on_delete=models.deletion.PROTECT,
                    related_name='runs',
                    to='reconciliation.matchingruleset'
                )),
                ('status', models.CharField(
                    choices=[
                        ('queued', 'Queued'),
                        ('running', 'Running'),
                        ('completed', 'Completed'),
                        ('failed', 'Failed'),
                        ('cancelled', 'Cancelled'),
                    ],
                    default='queued',
                    max_length=50
                )),
                ('date_from', models.DateField()),
                ('date_to', models.DateField()),
                ('provider_codes', django.contrib.postgres.fields.ArrayField(
                    base_field=models.CharField(max_length=50),
                    blank=True,
                    default=list,
                    size=None
                )),
                ('project_ids', django.contrib.postgres.fields.ArrayField(
                    base_field=models.UUIDField(),
                    blank=True,
                    default=list,
                    size=None
                )),
                ('transactions_processed', models.IntegerField(default=0)),
                ('auto_matched', models.IntegerField(default=0)),
                ('pending_review', models.IntegerField(default=0)),
                ('unmatched', models.IntegerField(default=0)),
                ('errors', models.IntegerField(default=0)),
                ('started_at', models.DateTimeField(blank=True, null=True)),
                ('completed_at', models.DateTimeField(blank=True, null=True)),
                ('started_by', models.UUIDField()),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('error_details', models.JSONField(blank=True, null=True)),
            ],
            options={
                'db_table': 'afms_reconciliation_run',
                'ordering': ['-created_at'],
            },
        ),

        # Reconciliation Match
        migrations.CreateModel(
            name='ReconciliationMatch',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('reconciliation_run', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=models.deletion.CASCADE,
                    related_name='matches',
                    to='reconciliation.reconciliationrun'
                )),
                ('inbound_transaction', models.ForeignKey(
                    on_delete=models.deletion.PROTECT,
                    related_name='matches',
                    to='reconciliation.inboundtransactionvault'
                )),
                ('schedule_line_id', models.UUIDField(db_index=True)),
                ('deal_id', models.UUIDField(db_index=True)),
                ('party_id', models.UUIDField(db_index=True)),
                ('rule_applied', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=models.deletion.PROTECT,
                    related_name='matches',
                    to='reconciliation.matchingrule'
                )),
                ('confidence_score', models.DecimalField(decimal_places=4, max_digits=5)),
                ('match_method', models.CharField(
                    choices=[
                        ('auto', 'Automatic Match'),
                        ('manual_single', 'Manual Single Match'),
                        ('manual_split', 'Manual Split Match'),
                        ('claim', 'Payment Claim Match'),
                    ],
                    default='auto',
                    max_length=50
                )),
                ('match_reasons', models.JSONField(default=list)),
                ('allocated_amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('amount_delta', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=15)),
                ('date_delta_days', models.IntegerField(default=0)),
                ('overpayment_amount', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=15)),
                ('overpayment_handling', models.CharField(
                    blank=True,
                    choices=[
                        ('credit_balance', 'Credit to Balance'),
                        ('refund_pending', 'Refund Pending'),
                        ('allocate_next', 'Allocate to Next Line'),
                    ],
                    max_length=50,
                    null=True
                )),
                ('status', models.CharField(
                    choices=[
                        ('proposed', 'Proposed'),
                        ('accepted', 'Accepted'),
                        ('rejected', 'Rejected'),
                        ('superseded', 'Superseded'),
                    ],
                    default='proposed',
                    max_length=50
                )),
                ('decided_by', models.UUIDField(blank=True, null=True)),
                ('decided_at', models.DateTimeField(blank=True, null=True)),
                ('decision_notes', models.TextField(blank=True)),
                ('requires_step_up', models.BooleanField(default=False)),
                ('step_up_completed', models.BooleanField(default=False)),
                ('step_up_method', models.CharField(blank=True, max_length=50, null=True)),
                ('receipt_id', models.UUIDField(blank=True, null=True)),
                ('journal_id', models.UUIDField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('audit_trail', models.JSONField(default=list)),
            ],
            options={
                'db_table': 'afms_reconciliation_match',
                'ordering': ['-confidence_score', '-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='reconciliationmatch',
            index=models.Index(fields=['schedule_line_id'], name='afms_recon_sched_idx'),
        ),
        migrations.AddIndex(
            model_name='reconciliationmatch',
            index=models.Index(fields=['deal_id'], name='afms_recon_deal_idx'),
        ),
        migrations.AddIndex(
            model_name='reconciliationmatch',
            index=models.Index(fields=['party_id'], name='afms_recon_party_idx'),
        ),
        migrations.AddIndex(
            model_name='reconciliationmatch',
            index=models.Index(fields=['status', 'created_at'], name='afms_recon_status_idx'),
        ),

        # Payment Claim
        migrations.CreateModel(
            name='PaymentClaim',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('claim_number', models.CharField(max_length=50, unique=True)),
                ('schedule_line_id', models.UUIDField(db_index=True)),
                ('deal_id', models.UUIDField(db_index=True)),
                ('party_id', models.UUIDField(db_index=True)),
                ('project_id', models.UUIDField(db_index=True)),
                ('plot_id', models.UUIDField(db_index=True)),
                ('claimed_amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('payment_date', models.DateField()),
                ('payer_phone', models.CharField(blank=True, max_length=50, null=True)),
                ('payer_reference', models.CharField(blank=True, max_length=200, null=True)),
                ('payer_name', models.CharField(blank=True, max_length=200, null=True)),
                ('payment_method', models.CharField(blank=True, max_length=50, null=True)),
                ('notes', models.TextField(blank=True)),
                ('status', models.CharField(
                    choices=[
                        ('draft', 'Draft'),
                        ('submitted', 'Submitted'),
                        ('under_review', 'Under Review'),
                        ('evidence_requested', 'Evidence Requested'),
                        ('matched', 'Matched'),
                        ('posted', 'Posted'),
                        ('rejected', 'Rejected'),
                        ('cancelled', 'Cancelled'),
                    ],
                    default='draft',
                    max_length=50
                )),
                ('submitted_by', models.UUIDField(blank=True, null=True)),
                ('submitted_at', models.DateTimeField(blank=True, null=True)),
                ('reviewed_by', models.UUIDField(blank=True, null=True)),
                ('reviewed_at', models.DateTimeField(blank=True, null=True)),
                ('review_notes', models.TextField(blank=True)),
                ('evidence_requested_by', models.UUIDField(blank=True, null=True)),
                ('evidence_requested_at', models.DateTimeField(blank=True, null=True)),
                ('evidence_request_notes', models.TextField(blank=True)),
                ('matched_transaction', models.ForeignKey(
                    blank=True,
                    null=True,
                    on_delete=models.deletion.PROTECT,
                    related_name='claims',
                    to='reconciliation.inboundtransactionvault'
                )),
                ('matched_by', models.UUIDField(blank=True, null=True)),
                ('matched_at', models.DateTimeField(blank=True, null=True)),
                ('rejected_by', models.UUIDField(blank=True, null=True)),
                ('rejected_at', models.DateTimeField(blank=True, null=True)),
                ('rejection_reason', models.TextField(blank=True)),
                ('rejection_code', models.CharField(blank=True, max_length=50, null=True)),
                ('receipt_id', models.UUIDField(blank=True, null=True)),
                ('county_code', models.CharField(db_index=True, max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
                ('audit_trail', models.JSONField(default=list)),
            ],
            options={
                'db_table': 'afms_payment_claim',
                'ordering': ['-created_at'],
            },
        ),
        migrations.AddIndex(
            model_name='paymentclaim',
            index=models.Index(fields=['status', 'created_at'], name='afms_claim_status_idx'),
        ),
        migrations.AddIndex(
            model_name='paymentclaim',
            index=models.Index(fields=['submitted_by'], name='afms_claim_submit_idx'),
        ),
        migrations.AddIndex(
            model_name='paymentclaim',
            index=models.Index(fields=['payer_phone'], name='afms_claim_phone_idx'),
        ),

        # Claim Evidence
        migrations.CreateModel(
            name='ClaimEvidence',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('claim', models.ForeignKey(
                    on_delete=models.deletion.CASCADE,
                    related_name='evidence',
                    to='reconciliation.paymentclaim'
                )),
                ('evidence_type', models.CharField(
                    choices=[
                        ('mpesa_message', 'M-Pesa Message Screenshot'),
                        ('bank_slip', 'Bank Deposit Slip'),
                        ('transfer_receipt', 'Transfer Receipt'),
                        ('sacco_receipt', 'SACCO Receipt'),
                        ('other', 'Other'),
                    ],
                    max_length=50
                )),
                ('document_pack_id', models.UUIDField()),
                ('document_id', models.UUIDField()),
                ('extracted_data', models.JSONField(blank=True, null=True)),
                ('uploaded_by', models.UUIDField()),
                ('uploaded_at', models.DateTimeField(auto_now_add=True)),
                ('notes', models.TextField(blank=True)),
            ],
            options={
                'db_table': 'afms_claim_evidence',
                'ordering': ['-uploaded_at'],
            },
        ),

        # Transaction Correction
        migrations.CreateModel(
            name='TransactionCorrection',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('correction_type', models.CharField(
                    choices=[
                        ('reversal', 'Reversal'),
                        ('adjustment', 'Adjustment'),
                        ('writeoff', 'Write-off'),
                    ],
                    max_length=50
                )),
                ('original_receipt_id', models.UUIDField()),
                ('original_journal_id', models.UUIDField()),
                ('correction_journal_id', models.UUIDField(blank=True, null=True)),
                ('original_amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('correction_amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('reason_code', models.CharField(max_length=50)),
                ('reason_description', models.TextField()),
                ('supporting_documents', models.JSONField(default=list)),
                ('requested_by', models.UUIDField()),
                ('requested_at', models.DateTimeField(auto_now_add=True)),
                ('approved_by', models.UUIDField(blank=True, null=True)),
                ('approved_at', models.DateTimeField(blank=True, null=True)),
                ('second_approver', models.UUIDField(blank=True, null=True)),
                ('second_approved_at', models.DateTimeField(blank=True, null=True)),
                ('status', models.CharField(
                    choices=[
                        ('pending', 'Pending Approval'),
                        ('approved', 'Approved'),
                        ('rejected', 'Rejected'),
                        ('posted', 'Posted'),
                    ],
                    default='pending',
                    max_length=50
                )),
                ('posted_at', models.DateTimeField(blank=True, null=True)),
                ('audit_trail', models.JSONField(default=list)),
            ],
            options={
                'db_table': 'afms_transaction_correction',
                'ordering': ['-requested_at'],
            },
        ),

        # Deal Payment Schedule
        migrations.CreateModel(
            name='DealPaymentSchedule',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('deal_id', models.UUIDField(db_index=True, unique=True)),
                ('party_id', models.UUIDField(db_index=True)),
                ('plot_id', models.UUIDField(db_index=True)),
                ('project_id', models.UUIDField(db_index=True)),
                ('total_amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('currency', models.CharField(default='KES', max_length=3)),
                ('status', models.CharField(
                    choices=[
                        ('requested', 'Requested'),
                        ('active', 'Active'),
                        ('amended', 'Amended'),
                        ('cancelled', 'Cancelled'),
                        ('completed', 'Completed'),
                    ],
                    default='requested',
                    max_length=50
                )),
                ('requested_at', models.DateTimeField(auto_now_add=True)),
                ('activated_at', models.DateTimeField(blank=True, null=True)),
                ('activated_by', models.UUIDField(blank=True, null=True)),
                ('county_code', models.CharField(db_index=True, max_length=10)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'afms_deal_payment_schedule',
                'ordering': ['-created_at'],
            },
        ),

        # Deal Payment Schedule Line
        migrations.CreateModel(
            name='DealPaymentScheduleLine',
            fields=[
                ('id', models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ('schedule', models.ForeignKey(
                    on_delete=models.deletion.CASCADE,
                    related_name='lines',
                    to='reconciliation.dealpaymentschedule'
                )),
                ('line_number', models.IntegerField()),
                ('line_type', models.CharField(
                    choices=[
                        ('deposit', 'Deposit'),
                        ('installment', 'Installment'),
                        ('final', 'Final Payment'),
                        ('admin_fee', 'Administrative Fee'),
                        ('legal_fee', 'Legal Fee'),
                        ('other', 'Other'),
                    ],
                    max_length=50
                )),
                ('description', models.CharField(max_length=200)),
                ('amount', models.DecimalField(decimal_places=2, max_digits=15)),
                ('amount_paid', models.DecimalField(decimal_places=2, default=Decimal('0.00'), max_digits=15)),
                ('due_date', models.DateField()),
                ('payment_reference', models.CharField(max_length=20, unique=True)),
                ('reference_checksum', models.CharField(max_length=10)),
                ('status', models.CharField(
                    choices=[
                        ('pending', 'Pending'),
                        ('partial', 'Partially Paid'),
                        ('paid', 'Paid'),
                        ('overdue', 'Overdue'),
                        ('waived', 'Waived'),
                    ],
                    default='pending',
                    max_length=50
                )),
                ('last_payment_at', models.DateTimeField(blank=True, null=True)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('updated_at', models.DateTimeField(auto_now=True)),
            ],
            options={
                'db_table': 'afms_deal_payment_schedule_line',
                'ordering': ['schedule', 'line_number'],
            },
        ),
        migrations.AddConstraint(
            model_name='dealpaymentscheduleline',
            constraint=models.UniqueConstraint(
                fields=('schedule', 'line_number'),
                name='uk_schedule_line_number'
            ),
        ),
        migrations.AddIndex(
            model_name='dealpaymentscheduleline',
            index=models.Index(fields=['payment_reference'], name='afms_line_ref_idx'),
        ),
        migrations.AddIndex(
            model_name='dealpaymentscheduleline',
            index=models.Index(fields=['due_date', 'status'], name='afms_line_due_idx'),
        ),
    ]









