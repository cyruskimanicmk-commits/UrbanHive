from django.db import migrations, models
from django.db.models import Q


class Migration(migrations.Migration):
    dependencies = [
        ("finance", "0001_initial"),
    ]

    operations = [
        migrations.AddConstraint(
            model_name="journalline",
            constraint=models.CheckConstraint(
                check=Q(debit_amount__gte=0) & Q(credit_amount__gte=0),
                name="journal_line_non_negative",
            ),
        ),
        migrations.AddConstraint(
            model_name="journalline",
            constraint=models.CheckConstraint(
                check=Q(debit_amount=0) | Q(credit_amount=0),
                name="journal_line_one_side_only",
            ),
        ),
        migrations.AddConstraint(
            model_name="journalline",
            constraint=models.CheckConstraint(
                check=Q(debit_amount__gt=0) | Q(credit_amount__gt=0),
                name="journal_line_non_zero",
            ),
        ),
    ]
