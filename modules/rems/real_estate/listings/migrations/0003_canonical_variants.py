from django.db import migrations, models
import uuid


class Migration(migrations.Migration):

    dependencies = [
        ("listings", "0002_listing_visibility"),
    ]

    operations = [
        migrations.AddField(
            model_name="location",
            name="google_place_id",
            field=models.CharField(blank=True, db_index=True, max_length=255),
        ),
        migrations.AddField(
            model_name="location",
            name="latitude",
            field=models.DecimalField(blank=True, db_index=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name="location",
            name="longitude",
            field=models.DecimalField(blank=True, db_index=True, decimal_places=6, max_digits=9, null=True),
        ),
        migrations.AddField(
            model_name="listing",
            name="canonical_url",
            field=models.URLField(blank=True, max_length=500, null=True, unique=True),
        ),
        migrations.AddField(
            model_name="listing",
            name="published_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
        migrations.AddField(
            model_name="listing",
            name="search_index_version",
            field=models.PositiveIntegerField(default=1),
        ),
        migrations.CreateModel(
            name="LandingPageVariant",
            fields=[
                ("id", models.UUIDField(default=uuid.uuid4, editable=False, primary_key=True, serialize=False)),
                ("canonical_url", models.URLField(max_length=500)),
                ("variant_url", models.URLField(max_length=500, unique=True)),
                ("utm_source", models.CharField(blank=True, max_length=255)),
                ("utm_medium", models.CharField(blank=True, max_length=255)),
                ("utm_campaign", models.CharField(blank=True, max_length=255)),
                ("utm_content", models.CharField(blank=True, max_length=255)),
                ("utm_term", models.CharField(blank=True, max_length=255)),
                ("gclid_template", models.CharField(blank=True, max_length=255)),
                ("fbclid_template", models.CharField(blank=True, max_length=255)),
                ("tracking_template", models.JSONField(blank=True, default=dict)),
                ("created_at", models.DateTimeField(auto_now_add=True)),
                ("listing", models.ForeignKey(on_delete=models.deletion.CASCADE, related_name="landing_variants", to="listings.listing")),
            ],
            options={
                "db_table": "landing_page_variants",
            },
        ),
        migrations.AddIndex(
            model_name="landingpagevariant",
            index=models.Index(fields=["listing", "created_at"], name="landing_var_listing_created_idx"),
        ),
    ]
