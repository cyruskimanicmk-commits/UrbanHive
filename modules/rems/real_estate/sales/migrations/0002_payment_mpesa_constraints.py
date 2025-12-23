from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("sales", "0001_initial_stub"),
    ]

    operations = [
        migrations.AlterField(
            model_name="payment",
            name="mpesa_receipt",
            field=models.CharField(blank=True, null=True, max_length=50, unique=True),
        ),
        migrations.AddIndex(
            model_name="payment",
            index=models.Index(fields=["mpesa_receipt"], name="sales_paym_mpesa_r_123abc_idx"),
        ),
        migrations.AddIndex(
            model_name="payment",
            index=models.Index(fields=["method", "paid_at"], name="sales_paym_method__456def_idx"),
        ),
    ]
