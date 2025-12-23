import uuid
from django.db import migrations, models
import django.db.models.deletion
from django.conf import settings


class Migration(migrations.Migration):

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("finance", "0004_payment_plans"),
    ]

    operations = [
        migrations.CreateModel(
            name="ReceiptApplication",
            fields=[
                (
                    "id",
                    models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False),
                ),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("updated_at", models.DateTimeField(auto_now=True)),
                (
                    "applied_amount",
                    models.DecimalField(max_digits=19, decimal_places=4),
                ),
                (
                    "applied_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="applied_receipts",
                        null=True,
                        blank=True,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "created_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="receiptapplication_created",
                        null=True,
                        blank=True,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "updated_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="receiptapplication_updated",
                        null=True,
                        blank=True,
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "receipt",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="applications",
                        to="finance.receipt",
                    ),
                ),
                (
                    "schedule_line",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.PROTECT,
                        related_name="receipt_applications",
                        to="finance.dealpaymentscheduleline",
                    ),
                ),
            ],
            options={
                "db_table": "finance_receipt_application",
            },
        ),
        migrations.AddIndex(
            model_name="receiptapplication",
            index=models.Index(
                fields=["schedule_line"], name="finance_rec_schedule_b3bd50_idx"
            ),
        ),
        migrations.AlterUniqueTogether(
            name="receiptapplication",
            unique_together={("receipt", "schedule_line")},
        ),
    ]
