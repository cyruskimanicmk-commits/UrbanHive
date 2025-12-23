from django.db import migrations, models
import django.db.models.deletion
import uuid
from decimal import Decimal


class Migration(migrations.Migration):

    dependencies = [
        ("finance", "0006_seed_chart_of_accounts"),
    ]

    operations = [
        migrations.CreateModel(
            name="InboundTransaction",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        help_text="Unique identifier",
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, help_text="Timestamp when record was created")),
                ("updated_at", models.DateTimeField(auto_now=True, help_text="Timestamp when record was last updated")),
                ("source_type", models.CharField(choices=[("BANK_STATEMENT", "Bank Statement"), ("MPESA_WEBHOOK", "M-Pesa Webhook"), ("MPESA_STATEMENT", "M-Pesa Statement"), ("CARD_GATEWAY", "Card Gateway"), ("MOBILE_MONEY", "Mobile Money")], db_index=True, max_length=50)),
                ("source_id", models.CharField(help_text="Provider transaction id / receipt", max_length=128)),
                ("transaction_date", models.DateTimeField(db_index=True)),
                ("amount", models.DecimalField(decimal_places=4, max_digits=19)),
                ("currency", models.CharField(default="KES", max_length=3)),
                ("payer_phone", models.CharField(blank=True, max_length=30)),
                ("payer_name", models.CharField(blank=True, max_length=255)),
                ("narrative", models.CharField(blank=True, max_length=255)),
                ("reference", models.CharField(blank=True, max_length=140)),
                ("raw_payload", models.JSONField(help_text="Exact provider payload as received")),
                ("payload_hash", models.CharField(db_index=True, max_length=128)),
                ("connector_version", models.CharField(max_length=50)),
                ("processor_version", models.CharField(max_length=50)),
                ("status", models.CharField(choices=[("UNMATCHED", "Unmatched"), ("MATCHED", "Matched"), ("POSTED", "Posted"), ("REJECTED", "Rejected")], db_index=True, default="UNMATCHED", max_length=20)),
                ("match_confidence", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=6)),
                ("ingestion_method", models.CharField(choices=[("WEBHOOK", "Webhook"), ("STATEMENT_IMPORT", "Statement Import"), ("MANUAL_UPLOAD", "Manual Upload")], default="WEBHOOK", max_length=30)),
                ("idempotency_key", models.CharField(db_index=True, max_length=255, unique=True)),
                ("dead_lettered_at", models.DateTimeField(blank=True, null=True)),
                ("dead_letter_reason", models.CharField(blank=True, max_length=255)),
                ("retry_count", models.IntegerField(default=0)),
                ("created_by", models.ForeignKey(blank=True, help_text="User who created this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="inboundtransaction_created", to="auth.user")),
                ("updated_by", models.ForeignKey(blank=True, help_text="User who last updated this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="inboundtransaction_updated", to="auth.user")),
            ],
            options={
                "db_table": "finance_inbound_transaction",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="MatchingRuleSet",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        help_text="Unique identifier",
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, help_text="Timestamp when record was created")),
                ("updated_at", models.DateTimeField(auto_now=True, help_text="Timestamp when record was last updated")),
                ("amount_tolerance", models.DecimalField(decimal_places=2, default=Decimal("1.00"), max_digits=10)),
                ("timing_window_days", models.IntegerField(default=3)),
                ("phone_weight", models.DecimalField(decimal_places=2, default=Decimal("0.35"), max_digits=5)),
                ("amount_weight", models.DecimalField(decimal_places=2, default=Decimal("0.45"), max_digits=5)),
                ("reference_weight", models.DecimalField(decimal_places=2, default=Decimal("0.20"), max_digits=5)),
                ("auto_match_threshold", models.DecimalField(decimal_places=2, default=Decimal("0.92"), max_digits=5)),
                ("allow_cross_customer", models.BooleanField(default=False)),
                ("created_by", models.ForeignKey(blank=True, help_text="User who created this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="matchingruleset_created", to="auth.user")),
                ("updated_by", models.ForeignKey(blank=True, help_text="User who last updated this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="matchingruleset_updated", to="auth.user")),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="matching_rule_sets", to="finance.projectsegment")),
            ],
            options={
                "db_table": "finance_matching_rule_set",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="ReconciliationRun",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        help_text="Unique identifier",
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, help_text="Timestamp when record was created")),
                ("updated_at", models.DateTimeField(auto_now=True, help_text="Timestamp when record was last updated")),
                ("run_type", models.CharField(choices=[("AUTO", "Auto"), ("MANUAL_REVIEW", "Manual Review")], default="AUTO", max_length=20)),
                ("status", models.CharField(choices=[("IN_PROGRESS", "In Progress"), ("REVIEW_PENDING", "Review Pending"), ("APPROVAL_PENDING", "Approval Pending"), ("POSTED", "Posted"), ("REJECTED", "Rejected")], db_index=True, default="IN_PROGRESS", max_length=20)),
                ("auto_match_count", models.IntegerField(default=0)),
                ("manual_match_count", models.IntegerField(default=0)),
                ("rejected_count", models.IntegerField(default=0)),
                ("variance_amount", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=19)),
                ("notes", models.TextField(blank=True)),
                ("created_by", models.ForeignKey(blank=True, help_text="User who created this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliationrun_created", to="auth.user")),
                ("updated_by", models.ForeignKey(blank=True, help_text="User who last updated this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliationrun_updated", to="auth.user")),
                ("approved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_runs_approved", to="auth.user")),
                ("bank_account", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="finance.bankaccount")),
                ("mpesa_account", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="finance.mpesaaccount")),
                ("project", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_runs", to="finance.projectsegment")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_runs_reviewed", to="auth.user")),
                ("started_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_runs_started", to="auth.user")),
            ],
            options={
                "db_table": "finance_reconciliation_run",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="PaymentClaim",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        help_text="Unique identifier",
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, help_text="Timestamp when record was created")),
                ("updated_at", models.DateTimeField(auto_now=True, help_text="Timestamp when record was last updated")),
                ("approval_status", models.CharField(choices=[("DRAFT", "Draft"), ("PENDING", "Pending Approval"), ("APPROVED", "Approved"), ("REJECTED", "Rejected"), ("CANCELLED", "Cancelled")], default="DRAFT", help_text="Approval status", max_length=20)),
                ("approved_at", models.DateTimeField(blank=True, help_text="Timestamp of approval", null=True)),
                ("approval_notes", models.TextField(blank=True, help_text="Notes from approver")),
                ("claimed_amount", models.DecimalField(decimal_places=4, max_digits=19)),
                ("payer_phone", models.CharField(blank=True, max_length=30)),
                ("claimed_reference", models.CharField(blank=True, max_length=140)),
                ("evidence_links", models.JSONField(blank=True, default=list)),
                ("notes", models.TextField(blank=True)),
                ("status", models.CharField(choices=[("SUBMITTED", "Submitted"), ("UNDER_REVIEW", "Under Review"), ("MORE_INFO", "More Info Requested"), ("REJECTED", "Rejected"), ("MATCHED", "Matched")], db_index=True, default="SUBMITTED", max_length=20)),
                ("reason_code", models.CharField(blank=True, max_length=50)),
                ("review_required", models.BooleanField(default=True)),
                ("created_by", models.ForeignKey(blank=True, help_text="User who created this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="paymentclaim_created", to="auth.user")),
                ("updated_by", models.ForeignKey(blank=True, help_text="User who last updated this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="paymentclaim_updated", to="auth.user")),
                ("approved_by", models.ForeignKey(blank=True, help_text="User who approved", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="paymentclaim_approved", to="auth.user")),
                ("deal", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="payment_claims", to="finance.deal")),
                ("matched_inbound", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="payment_claims", to="finance.inboundtransaction")),
                ("matched_receipt", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="payment_claims", to="finance.receipt")),
                ("reviewed_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="payment_claims_reviewed", to="auth.user")),
                ("schedule_line", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="payment_claims", to="finance.dealpaymentscheduleline")),
            ],
            options={
                "db_table": "finance_payment_claim",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="ReconciliationMatch",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        help_text="Unique identifier",
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True, help_text="Timestamp when record was created")),
                ("updated_at", models.DateTimeField(auto_now=True, help_text="Timestamp when record was last updated")),
                ("method", models.CharField(choices=[("AUTO", "Auto"), ("MANUAL", "Manual"), ("CLAIM", "Claim Assisted")], default="AUTO", max_length=20)),
                ("confidence", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=6)),
                ("allocated_amount", models.DecimalField(decimal_places=4, max_digits=19)),
                ("allocation_detail", models.JSONField(blank=True, default=dict)),
                ("requires_dual_control", models.BooleanField(default=False)),
                ("created_by", models.ForeignKey(blank=True, help_text="User who created this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliationmatch_created", to="auth.user")),
                ("updated_by", models.ForeignKey(blank=True, help_text="User who last updated this record", null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliationmatch_updated", to="auth.user")),
                ("approved_by", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_matches_approved", to="auth.user")),
                ("inbound", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="matches", to="finance.inboundtransaction")),
                ("posted_journal", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_matches", to="finance.journal")),
                ("receipt", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_matches", to="finance.receipt")),
                ("run", models.ForeignKey(on_delete=django.db.models.deletion.PROTECT, related_name="matches", to="finance.reconciliationrun")),
                ("schedule_line", models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="reconciliation_matches", to="finance.dealpaymentscheduleline")),
            ],
            options={
                "db_table": "finance_reconciliation_match",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="account",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="inbound_transactions", to="finance.bankaccount"),
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="channel_dimension",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="inbound_channel_dimensions", to="finance.dimension"),
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="county",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="finance.locationsegment"),
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="matched_line",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="matched_inbound_transactions", to="finance.dealpaymentscheduleline"),
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="matched_receipt",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="matched_inbound_transactions", to="finance.receipt"),
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="mpesa_account",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="inbound_transactions", to="finance.mpesaaccount"),
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="parcel_dimension",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="inbound_parcel_dimensions", to="finance.dimension"),
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="plot_dimension",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, related_name="inbound_plot_dimensions", to="finance.dimension"),
        ),
        migrations.AddField(
            model_name="inboundtransaction",
            name="project",
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.PROTECT, to="finance.projectsegment"),
        ),
        migrations.AlterUniqueTogether(
            name="inboundtransaction",
            unique_together={("source_type", "source_id")},
        ),
        migrations.AlterIndexTogether(
            name="inboundtransaction",
            index_together={("transaction_date", "status"), ("reference", "status"), ("payer_phone", "amount")},
        ),
        migrations.AlterUniqueTogether(
            name="matchingruleset",
            unique_together={("project", "created_at")},
        ),
        migrations.AlterIndexTogether(
            name="matchingruleset",
            index_together=set(),
        ),
        migrations.AlterIndexTogether(
            name="paymentclaim",
            index_together={("status", "payer_phone"), ("deal", "status")},
        ),
        migrations.AlterIndexTogether(
            name="reconciliationmatch",
            index_together={("method", "confidence"), ("run", "schedule_line")},
        ),
        migrations.AlterIndexTogether(
            name="reconciliationrun",
            index_together={("project", "status")},
        ),
    ]
