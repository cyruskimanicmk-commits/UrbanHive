from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ("core", "0002_canonical_entities"),
    ]

    operations = [
        migrations.CreateModel(
            name="EventGatewayEvent",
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
                ("name", models.CharField(max_length=100, db_index=True)),
                ("source", models.CharField(max_length=50, db_index=True)),
                ("listing_id", models.UUIDField(blank=True, null=True, db_index=True)),
                ("lead_id", models.UUIDField(blank=True, null=True, db_index=True)),
                ("deal_id", models.UUIDField(blank=True, null=True, db_index=True)),
                ("location_id", models.UUIDField(blank=True, null=True, db_index=True)),
                ("session_id", models.CharField(max_length=255, blank=True, db_index=True)),
                ("payload", models.JSONField(default=dict, blank=True)),
                ("dedup_key", models.CharField(max_length=255, unique=True, db_index=True)),
                ("signature", models.CharField(max_length=255, blank=True)),
                (
                    "status",
                    models.CharField(
                        max_length=50,
                        choices=[
                            ("accepted", "Accepted"),
                            ("fanned_out", "Fanned Out"),
                            ("failed", "Failed"),
                            ("dlq", "Dead Lettered"),
                        ],
                        default="accepted",
                        db_index=True,
                    ),
                ),
                ("meta_receipt", models.JSONField(default=dict, blank=True)),
                ("google_receipt", models.JSONField(default=dict, blank=True)),
                ("dlq_ref", models.CharField(max_length=255, blank=True)),
                ("retries", models.PositiveIntegerField(default=0)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("updated_at", models.DateTimeField(auto_now=True, db_index=True)),
            ],
            options={
                "db_table": "event_gateway_events",
            },
        ),
        migrations.AddIndex(
            model_name="eventgatewayevent",
            index=models.Index(fields=["name", "created_at"], name="event_gateway_name_idx"),
        ),
        migrations.AddIndex(
            model_name="eventgatewayevent",
            index=models.Index(fields=["source", "created_at"], name="event_gateway_source_idx"),
        ),
        migrations.AddIndex(
            model_name="eventgatewayevent",
            index=models.Index(fields=["status", "created_at"], name="event_gateway_status_idx"),
        ),
    ]
