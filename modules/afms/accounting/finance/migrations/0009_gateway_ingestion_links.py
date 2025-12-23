from django.db import migrations, models
import django.db.models.deletion
from decimal import Decimal


class Migration(migrations.Migration):

    dependencies = [
        ("finance", "0008_payments_integration"),
    ]

    operations = [
        migrations.CreateModel(
            name="GatewayProviderConfig",
            fields=[
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("provider_code", models.CharField(max_length=50, primary_key=True, serialize=False)),
                ("display_name", models.CharField(max_length=100)),
                (
                    "status",
                    models.CharField(
                        choices=[("ACTIVE", "Active"), ("PAUSED", "Paused"), ("DISABLED", "Disabled")],
                        default="PAUSED",
                        max_length=20,
                    ),
                ),
                ("vault_secret_ref", models.CharField(max_length=255, help_text="Reference to secret bundle in vault")),
                ("webhook_secret_ref", models.CharField(blank=True, max_length=255)),
                ("allowed_ips", models.JSONField(blank=True, default=list)),
                ("features", models.JSONField(blank=True, default=dict)),
                ("created_by_admin", models.CharField(blank=True, max_length=50)),
                ("approved_by_admin", models.CharField(blank=True, max_length=50)),
                ("dual_control_token", models.CharField(blank=True, max_length=100)),
            ],
            options={
                "db_table": "finance_gateway_provider_config",
            },
        ),
        migrations.CreateModel(
            name="GatewayWebhookLog",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("provider_code", models.CharField(db_index=True, max_length=50)),
                ("received_at", models.DateTimeField(auto_now_add=True)),
                ("headers", models.JSONField(default=dict)),
                ("body", models.JSONField(default=dict)),
                ("signature_valid", models.BooleanField(default=False)),
                (
                    "status",
                    models.CharField(
                        choices=[("ACCEPTED", "Accepted"), ("REJECTED", "Rejected")],
                        default="ACCEPTED",
                        max_length=20,
                    ),
                ),
                ("idempotency_key", models.CharField(db_index=True, max_length=255)),
                ("raw_hash", models.CharField(db_index=True, max_length=128)),
            ],
            options={
                "db_table": "finance_gateway_webhook_log",
                "ordering": ["-received_at"],
            },
        ),
        migrations.CreateModel(
            name="InboundTransactionVault",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("provider_code", models.CharField(db_index=True, max_length=50)),
                ("provider_tx_id", models.CharField(db_index=True, max_length=128)),
                ("payment_intent_id", models.CharField(blank=True, max_length=128)),
                ("schedule_line_ref", models.CharField(blank=True, max_length=140)),
                ("amount", models.DecimalField(decimal_places=4, max_digits=19)),
                ("fee_amount", models.DecimalField(decimal_places=4, default=Decimal("0.0000"), max_digits=19)),
                ("net_amount", models.DecimalField(decimal_places=4, max_digits=19)),
                ("currency", models.CharField(default="KES", max_length=3)),
                (
                    "status",
                    models.CharField(
                        choices=[
                            ("RECEIVED", "Received"),
                            ("PENDING_MATCH", "Pending Match"),
                            ("MATCHED", "Matched"),
                            ("POSTED", "Posted"),
                            ("REJECTED", "Rejected"),
                        ],
                        db_index=True,
                        default="RECEIVED",
                        max_length=20,
                    ),
                ),
                ("payer_phone", models.CharField(blank=True, max_length=30)),
                ("payer_name", models.CharField(blank=True, max_length=255)),
                ("reference", models.CharField(blank=True, max_length=140)),
                ("raw_payload", models.JSONField()),
                ("payload_hash", models.CharField(db_index=True, max_length=128)),
                ("connector_version", models.CharField(max_length=50)),
                ("processor_version", models.CharField(max_length=50)),
                ("occurred_at", models.DateTimeField(blank=True, null=True)),
                ("settled_at", models.DateTimeField(blank=True, null=True)),
                ("settlement_batch_id", models.CharField(blank=True, max_length=128)),
                ("idempotency_key", models.CharField(db_index=True, max_length=255, unique=True)),
            ],
            options={
                "db_table": "finance_inbound_transaction_vault",
                "unique_together": {("provider_code", "provider_tx_id")},
                "indexes": [
                    models.Index(fields=["provider_code", "status"]),
                    models.Index(fields=["reference"]),
                    models.Index(fields=["payer_phone", "amount"]),
                ],
            },
        ),
        migrations.CreateModel(
            name="GatewaySettlementBatch",
            fields=[
                ("id", models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("provider_code", models.CharField(db_index=True, max_length=50)),
                ("settlement_batch_id", models.CharField(db_index=True, max_length=128)),
                ("period_start", models.DateTimeField()),
                ("period_end", models.DateTimeField()),
                ("currency", models.CharField(default="KES", max_length=3)),
                ("total_gross", models.DecimalField(decimal_places=4, max_digits=19)),
                ("total_fees", models.DecimalField(decimal_places=4, max_digits=19)),
                ("total_net", models.DecimalField(decimal_places=4, max_digits=19)),
                ("raw_payload", models.JSONField()),
                ("payload_hash", models.CharField(db_index=True, max_length=128)),
            ],
            options={
                "db_table": "finance_gateway_settlement_batch",
                "unique_together": {("provider_code", "settlement_batch_id")},
            },
        ),
        migrations.AddField(
            model_name="receipt",
            name="gateway_inbound",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="receipts",
                to="finance.inboundtransactionvault",
                help_text="Linked inbound transaction vault record",
            ),
        ),
        migrations.AddField(
            model_name="receipt",
            name="gateway_settlement_batch",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="receipts",
                to="finance.gatewaysettlementbatch",
                help_text="Settlement batch this receipt belongs to (if any)",
            ),
        ),
        migrations.AddField(
            model_name="journal",
            name="gateway_settlement_batch",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="journals",
                to="finance.gatewaysettlementbatch",
                help_text="Settlement batch that influenced this posting",
            ),
        ),
        migrations.AddField(
            model_name="journal",
            name="inbound_transaction_vault",
            field=models.ForeignKey(
                blank=True,
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name="journals",
                to="finance.inboundtransactionvault",
                help_text="Inbound transaction that sourced this journal",
            ),
        ),
        migrations.AddField(
            model_name="journal",
            name="posting_policy_version",
            field=models.CharField(blank=True, max_length=20, help_text="Policy version applied at posting time"),
        ),
        migrations.AddField(
            model_name="dealpaymentscheduleline",
            name="payment_reference",
            field=models.CharField(
                blank=True,
                db_index=True,
                help_text="Universal payment reference tied to this schedule line.",
                max_length=120,
            ),
        ),
        migrations.AddField(
            model_name="dealpaymentscheduleline",
            name="policy_version",
            field=models.CharField(
                blank=True, help_text="Posting/matching policy version at creation time.", max_length=20
            ),
        ),
        migrations.AddField(
            model_name="dealpaymentscheduleline",
            name="reference_checksum",
            field=models.CharField(blank=True, help_text="Checksum for truncated reference validation.", max_length=12),
        ),
        migrations.AddIndex(
            model_name="dealpaymentscheduleline",
            index=models.Index(fields=["payment_reference"], name="finance_dea_payment_93c5d1_idx"),
        ),
    ]
