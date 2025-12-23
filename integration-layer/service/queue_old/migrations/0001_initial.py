from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    initial = True

    dependencies = []

    operations = [
        migrations.CreateModel(
            name="DeadLetterEntry",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("topic", models.CharField(max_length=100, db_index=True)),
                ("payload", models.JSONField()),
                ("reason", models.CharField(max_length=255, blank=True)),
                ("created_at", models.DateTimeField(auto_now_add=True, db_index=True)),
                ("replayed_at", models.DateTimeField(null=True, blank=True)),
                ("replay_status", models.CharField(max_length=20, choices=[("PENDING", "PENDING"), ("REPLAYED", "REPLAYED"), ("FAILED", "FAILED")], default="PENDING", db_index=True)),
                ("error_message", models.TextField(blank=True)),
            ],
            options={
                "db_table": "queue_dead_letter",
                "indexes": [models.Index(fields=["topic", "replay_status", "created_at"])],
            },
        ),
    ]
