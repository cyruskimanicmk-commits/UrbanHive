from django.conf import settings
from django.db import migrations, models
import uuid


def noop_forward(apps, schema_editor):
    Listing = apps.get_model("listings", "Listing")
    Listing.objects.all().update(visibility="internal", effective_state="draft")


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):
    dependencies = [
        ("listings", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="listing",
            name="visibility",
            field=models.CharField(
                choices=[("public", "Public"), ("internal", "Internal"), ("archived", "Archived")],
                default="internal",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="listing",
            name="effective_state",
            field=models.CharField(max_length=50, default="draft", db_index=True),
        ),
        migrations.CreateModel(
            name="ListingVersion",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("data", models.JSONField(default=dict, blank=True)),
                ("visibility", models.CharField(max_length=20, choices=[("public", "Public"), ("internal", "Internal"), ("archived", "Archived")])),
                ("publication_state", models.CharField(max_length=20, blank=True)),
                ("version_no", models.PositiveIntegerField()),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("listing", models.ForeignKey(on_delete=models.CASCADE, related_name="versions", to="listings.listing")),
                ("created_by", models.ForeignKey(null=True, blank=True, on_delete=models.SET_NULL, to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "db_table": "listing_versions",
                "ordering": ["-created_at"],
            },
        ),
        migrations.AddConstraint(
            model_name="listing",
            constraint=models.CheckConstraint(
                check=~(models.Q(visibility="archived") & models.Q(status="published")),
                name="listing_no_public_when_archived",
            ),
        ),
        migrations.RunPython(noop_forward, noop_reverse),
        migrations.AddIndex(
            model_name="listing",
            index=models.Index(fields=["visibility", "effective_state"], name="listing_vis_eff_idx"),
        ),
    ]
