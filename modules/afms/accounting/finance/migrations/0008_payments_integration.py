from django.db import migrations, models
import django.db.models.deletion
import uuid
from decimal import Decimal


class Migration(migrations.Migration):

    dependencies = [
        ("finance", "0007_reconciliation_ext"),
    ]

    operations = [
        migrations.CreateModel(
            name="ConnectorConfig",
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
                (
                    "approval_status",
                    models.CharField(
                        choices=[
                            ("DRAFT", "Draft"),
                            ("PENDING", "Pending Approval"),
                            ("APPROVED", "Approved"),
                            ("REJECTED", "Rejected"),
                            ("CANCELLED", "Cancelled"),
                        ],
                        default="DRAFT",
                        help_text="Approval status",
                        max_length=20,
                    ),
                ),
                ("approved_at", models.DateTimeField(blank=True, help_text="Timestamp of approval", null=True)),
                ("approval_notes", models.TextField(blank=True, help_text="Notes from approver")),
                (
                    "connector",
                    models.CharField(
                        choices=[("FLUTTERWAVE", "Flutterwave"), ("BANK_API_GENERIC", "Generic Bank API")],
                        max_length=50,
                        unique=True,
                    ),
                ),
                ("config", models.JSONField(blank=True, default=dict, help_text="Non-secret configuration.")),
                (
                    "secret_ref",
                    models.CharField(
                        help_text="Reference to vault/secret manager entry for API keys and signing secrets.",
                        max_length=255,
                    ),
                ),
                (
                    "webhook_signing_secret_ref",
                    models.CharField(
                        help_text="Reference to vault/secret manager entry for webhook signature verification.",
                        max_length=255,
                    ),
                ),
                ("rate_limit_per_min", models.IntegerField(default=60)),
                (
                    "status",
                    models.CharField(
                        choices=[("ACTIVE", "Active"), ("DISABLED", "Disabled")],
                        db_index=True,
                        default="ACTIVE",
                        max_length=20,
                    ),
                ),
                ("rotated_at", models.DateTimeField(blank=True, null=True)),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who created this record",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="connectorconfig_created",
                        to="auth.user",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who last updated this record",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="connectorconfig_updated",
                        to="auth.user",
                    ),
                ),
                (
                    "approved_by",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who approved",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="connectorconfig_approved",
                        to="auth.user",
                    ),
                ),
                (
                    "admin_approved_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="connector_admin_approvals",
                        to="auth.user",
                    ),
                ),
                (
                    "second_admin_approved_by",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="connector_second_admin_approvals",
                        to="auth.user",
                    ),
                ),
            ],
            options={
                "db_table": "finance_connector_config",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="PaymentIntent",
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
                (
                    "approval_status",
                    models.CharField(
                        choices=[
                            ("DRAFT", "Draft"),
                            ("PENDING", "Pending Approval"),
                            ("APPROVED", "Approved"),
                            ("REJECTED", "Rejected"),
                            ("CANCELLED", "Cancelled"),
                        ],
                        default="DRAFT",
                        help_text="Approval status",
                        max_length=20,
                    ),
                ),
                ("approved_at", models.DateTimeField(blank=True, help_text="Timestamp of approval", null=True)),
                ("approval_notes", models.TextField(blank=True, help_text="Notes from approver")),
                (
                    "intent_type",
                    models.CharField(
                        choices=[
                            ("DEPOSIT", "Deposit"),
                            ("INSTALLMENT", "Installment"),
                            ("REFUND", "Refund"),
                            ("VENDOR_PAYOUT", "Vendor Payout"),
                            ("COMMISSION_PAYOUT", "Commission Payout"),
                        ],
                        max_length=30,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("CREATED", "Created"),
                            ("REQUIRES_ACTION", "Requires Action"),
                            ("PROCESSING", "Processing"),
                            ("SUCCEEDED", "Succeeded"),
                            ("FAILED", "Failed"),
                            ("CANCELLED", "Cancelled"),
                            ("EXPIRED", "Expired"),
                        ],
                        db_index=True,
                        default="CREATED",
                        max_length=30,
                    ),
                ),
                ("customer_id", models.CharField(db_index=True, max_length=64)),
                ("amount", models.DecimalField(decimal_places=4, max_digits=19)),
                ("currency", models.CharField(default="KES", max_length=3)),
                ("customer_reference", models.CharField(db_index=True, help_text="Short code shared with customer", max_length=40)),
                ("provider_intent_id", models.CharField(blank=True, db_index=True, max_length=128)),
                (
                    "connector",
                    models.CharField(
                        choices=[("FLUTTERWAVE", "Flutterwave"), ("BANK_API_GENERIC", "Generic Bank API")], max_length=50
                    ),
                ),
                ("idempotency_key", models.CharField(db_index=True, max_length=255, unique=True)),
                ("metadata", models.JSONField(blank=True, default=dict)),
                ("expires_at", models.DateTimeField(blank=True, null=True)),
                ("dual_control_required", models.BooleanField(default=False)),
                (
                    "approved_by",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who approved",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="payment_intents_approved",
                        to="auth.user",
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who created this record",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="paymentintent_created",
                        to="auth.user",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who last updated this record",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="paymentintent_updated",
                        to="auth.user",
                    ),
                ),
                (
                    "deal",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="payment_intents",
                        to="finance.deal",
                    ),
                ),
                (
                    "journal",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="payment_intents",
                        to="finance.journal",
                    ),
                ),
                (
                    "receipt",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="payment_intents",
                        to="finance.receipt",
                    ),
                ),
                (
                    "schedule_line",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="payment_intents",
                        to="finance.dealpaymentscheduleline",
                    ),
                ),
            ],
            options={
                "db_table": "finance_payment_intent",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="StatementLine",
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
                ("statement_date", models.DateField()),
                ("value_date", models.DateField()),
                ("amount", models.DecimalField(decimal_places=4, max_digits=19)),
                ("currency", models.CharField(default="KES", max_length=3)),
                ("reference", models.CharField(db_index=True, max_length=140)),
                ("narrative", models.CharField(blank=True, max_length=255)),
                ("hash", models.CharField(db_index=True, max_length=128)),
                ("raw_payload", models.JSONField()),
                (
                    "connector",
                    models.CharField(
                        choices=[("FLUTTERWAVE", "Flutterwave"), ("BANK_API_GENERIC", "Generic Bank API")], max_length=50
                    ),
                ),
                (
                    "ingestion_method",
                    models.CharField(
                        choices=[("API_PULL", "API Pull"), ("FILE_UPLOAD", "File Upload"), ("MANUAL_UPLOAD", "Manual Upload")],
                        default="API_PULL",
                        max_length=30,
                    ),
                ),
                (
                    "status",
                    models.CharField(
                        choices=[("UNMATCHED", "Unmatched"), ("MATCHED", "Matched"), ("POSTED", "Posted")],
                        db_index=True,
                        default="UNMATCHED",
                        max_length=20,
                    ),
                ),
                (
                    "account",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT, related_name="statement_lines", to="finance.bankaccount"
                    ),
                ),
                (
                    "channel_dimension",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="statement_channel_dimensions",
                        to="finance.dimension",
                    ),
                ),
                (
                    "county",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="finance.locationsegment",
                    ),
                ),
                (
                    "project",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        to="finance.projectsegment",
                    ),
                ),
            ],
            options={
                "db_table": "finance_statement_line",
                "ordering": ["-created_at"],
                "unique_together": {("account", "hash")},
            },
        ),
        migrations.CreateModel(
            name="SettlementBatch",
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
                (
                    "connector",
                    models.CharField(
                        choices=[("FLUTTERWAVE", "Flutterwave"), ("BANK_API_GENERIC", "Generic Bank API")], max_length=50
                    ),
                ),
                ("batch_reference", models.CharField(db_index=True, max_length=128)),
                ("period_start", models.DateTimeField()),
                ("period_end", models.DateTimeField()),
                ("total_gross", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=19)),
                ("total_fees", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=19)),
                ("total_net", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=19)),
                ("currency", models.CharField(default="KES", max_length=3)),
                (
                    "status",
                    models.CharField(
                        choices=[("OPEN", "Open"), ("POSTED", "Posted"), ("RECONCILED", "Reconciled")],
                        default="OPEN",
                        max_length=20,
                    ),
                ),
                (
                    "payout_account",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="settlement_batches",
                        to="finance.bankaccount",
                    ),
                ),
            ],
            options={
                "db_table": "finance_settlement_batch",
                "ordering": ["-created_at"],
            },
        ),
        migrations.CreateModel(
            name="ExternalTransaction",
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
                (
                    "source_type",
                    models.CharField(
                        choices=[("GATEWAY_WEBHOOK", "Gateway Webhook"), ("BANK_STATEMENT", "Bank Statement"), ("MANUAL_UPLOAD", "Manual Upload")],
                        db_index=True,
                        max_length=30,
                    ),
                ),
                ("source_id", models.CharField(db_index=True, help_text="Provider transaction id", max_length=128)),
                ("amount", models.DecimalField(decimal_places=4, max_digits=19)),
                ("currency", models.CharField(default="KES", max_length=3)),
                ("fee_amount", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=19)),
                ("net_amount", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=19)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("RECEIVED", "Received"),
                            ("PENDING_CLEARING", "Pending Clearing"),
                            ("SETTLED", "Settled"),
                            ("FAILED", "Failed"),
                            ("CHARGEDBACK", "Chargeback"),
                            ("REFUNDED", "Refunded"),
                        ],
                        db_index=True,
                        default="RECEIVED",
                        max_length=30,
                    ),
                ),
                ("raw_payload", models.JSONField()),
                ("payload_hash", models.CharField(db_index=True, max_length=128)),
                ("connector_version", models.CharField(max_length=50)),
                ("processor_version", models.CharField(max_length=50)),
                ("occurred_at", models.DateTimeField(db_index=True)),
                ("settled_at", models.DateTimeField(blank=True, null=True)),
                ("idempotency_key", models.CharField(db_index=True, max_length=255, unique=True)),
                (
                    "account",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="external_transactions",
                        to="finance.bankaccount",
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who created this record",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="externaltransaction_created",
                        to="auth.user",
                    ),
                ),
                (
                    "mpesa_account",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="external_transactions",
                        to="finance.mpesaaccount",
                    ),
                ),
                (
                    "payment_intent",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="external_transactions",
                        to="finance.paymentintent",
                    ),
                ),
                (
                    "statement_line",
                    models.ForeignKey(
                        blank=True,
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="external_transactions",
                        to="finance.statementline",
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        blank=True,
                        help_text="User who last updated this record",
                        null=True,
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="externaltransaction_updated",
                        to="auth.user",
                    ),
                ),
            ],
            options={
                "db_table": "finance_external_transaction",
                "ordering": ["-created_at"],
                "unique_together": {("source_type", "source_id")},
            },
        ),
        migrations.CreateModel(
            name="SettlementBatchItem",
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
                ("allocated_gross", models.DecimalField(decimal_places=4, max_digits=19)),
                ("allocated_fee", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=19)),
                ("allocated_net", models.DecimalField(decimal_places=4, max_digits=19)),
                (
                    "batch",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="items",
                        to="finance.settlementbatch",
                    ),
                ),
                (
                    "external_transaction",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="settlement_items",
                        to="finance.externaltransaction",
                    ),
                ),
            ],
            options={
                "db_table": "finance_settlement_batch_item",
                "ordering": ["-created_at"],
                "unique_together": {("batch", "external_transaction")},
            },
        ),
        migrations.AddField(
            model_name="reconciliationmatch",
            name="decision",
            field=models.CharField(
                blank=True,
                choices=[("APPROVED", "Approved"), ("REJECTED", "Rejected")],
                db_index=True,
                max_length=20,
                null=True,
            ),
        ),
        migrations.AddField(
            model_name="reconciliationmatch",
            name="decision_reason",
            field=models.CharField(blank=True, max_length=255),
        ),
        migrations.AddField(
            model_name="reconciliationmatch",
            name="decided_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="reconciliationmatch",
            name="decided_by",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="reconciliation_matches_decided",
                to="auth.user",
            ),
        ),
        migrations.AddField(
            model_name="reconciliationmatch",
            name="external_transaction",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="reconciliation_matches",
                to="finance.externaltransaction",
            ),
        ),
        migrations.AddField(
            model_name="reconciliationmatch",
            name="statement_line",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="reconciliation_matches",
                to="finance.statementline",
            ),
        ),
        migrations.AddIndex(
            model_name="reconciliationmatch",
            index=models.Index(fields=["decision", "created_at"], name="finance_rec_decisi_3433e0_idx"),
        ),
        migrations.AddIndex(
            model_name="paymentintent",
            index=models.Index(fields=["customer_reference", "status"], name="finance_pay_customer_45c996_idx"),
        ),
        migrations.AddIndex(
            model_name="paymentintent",
            index=models.Index(fields=["deal", "status"], name="finance_pay_deal_id_53cc5f_idx"),
        ),
        migrations.AddIndex(
            model_name="externaltransaction",
            index=models.Index(fields=["status", "occurred_at"], name="finance_ext_status_715588_idx"),
        ),
        migrations.AddIndex(
            model_name="externaltransaction",
            index=models.Index(fields=["payment_intent", "status"], name="finance_ext_payment_b26024_idx"),
        ),
        migrations.AddIndex(
            model_name="statementline",
            index=models.Index(fields=["statement_date", "status"], name="finance_sta_stateme_5f1c3d_idx"),
        ),
        migrations.AddIndex(
            model_name="settlementbatch",
            index=models.Index(fields=["connector", "batch_reference"], name="finance_set_connect_66476f_idx"),
        ),
    ]
