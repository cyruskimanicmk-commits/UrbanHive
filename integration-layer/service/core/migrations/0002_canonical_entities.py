from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0001_identity_rbac"),
    ]

    operations = [
        migrations.CreateModel(
            name="CanonicalEntity",
            fields=[
                (
                    "id",
                    models.UUIDField(
                        default=uuid.uuid4,
                        editable=False,
                        primary_key=True,
                        serialize=False,
                    ),
                ),
                (
                    "entity_type",
                    models.CharField(
                        choices=[
                            ("LISTING", "Listing"),
                            ("PLOT", "Plot"),
                            ("DEAL", "Deal"),
                            ("CUSTOMER", "Customer"),
                            ("PAYMENT_SCHEDULE", "Payment Schedule"),
                            ("SCHEDULE_LINE", "Payment Schedule Line"),
                            ("RECEIPT", "Receipt"),
                            ("INVOICE", "Invoice"),
                            ("JOURNAL", "Journal"),
                            ("STATEMENT_LINE", "Statement Line"),
                            ("VENDOR", "Vendor"),
                            ("EMPLOYEE", "Employee"),
                            ("DOCUMENT_PACK", "Document Pack"),
                        ],
                        max_length=50,
                    ),
                ),
                ("entity_id", models.UUIDField(help_text="Shared UUID across modules")),
                (
                    "source_system",
                    models.CharField(
                        max_length=50,
                        help_text="System that originated this canonical entity",
                    ),
                ),
                (
                    "metadata",
                    models.JSONField(
                        default=dict,
                        blank=True,
                        help_text="Relationship metadata (e.g., plot_id, listing_id)",
                    ),
                ),
                (
                    "checksum",
                    models.CharField(
                        blank=True,
                        max_length=64,
                        help_text="Optional checksum for metadata payloads",
                    ),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                ("retired_at", models.DateTimeField(blank=True, null=True)),
            ],
            options={
                "db_table": "canonical_entities",
                "unique_together": {("entity_type", "entity_id")},
            },
        ),
        migrations.AddIndex(
            model_name="canonicalentity",
            index=models.Index(
                fields=["entity_type", "entity_id"],
                name="canonical_entity_idx",
            ),
        ),
    ]
