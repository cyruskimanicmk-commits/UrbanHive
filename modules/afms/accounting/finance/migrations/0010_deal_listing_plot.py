from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("finance", "0009_gateway_ingestion_links"),
    ]

    operations = [
        migrations.AddField(
            model_name="deal",
            name="listing_id",
            field=models.UUIDField(
                blank=True,
                null=True,
                db_index=True,
                help_text="ListingId from canonical registry",
            ),
        ),
        migrations.AddField(
            model_name="deal",
            name="plot_id",
            field=models.UUIDField(
                blank=True,
                null=True,
                db_index=True,
                help_text="PlotId from canonical registry",
            ),
        ),
        migrations.AddIndex(
            model_name="deal",
            index=models.Index(
                fields=["listing_id"],
                name="deal_listing_idx",
            ),
        ),
        migrations.AddIndex(
            model_name="deal",
            index=models.Index(
                fields=["plot_id"],
                name="deal_plot_idx",
            ),
        ),
    ]
