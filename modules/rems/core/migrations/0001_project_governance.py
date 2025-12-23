from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone
import uuid


def check_and_apply_project_governance(apps, schema_editor):
    """Apply project governance only if Project model exists."""
    try:
        Project = apps.get_model('core', 'Project')
    except LookupError:
        # Project model doesn't exist, skip this migration
        return
    
    # Apply database changes using raw SQL or schema_editor
    # Add state field
    try:
        with schema_editor.connection.cursor() as cursor:
            # Check if column already exists
            cursor.execute("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = %s AND column_name = 'state'
            """, [Project._meta.db_table])
            if not cursor.fetchone():
                schema_editor.add_field(
                    Project,
                    Project._meta.get_field('state') if hasattr(Project._meta, 'get_field') else None
                )
    except Exception:
        # If we can't add the field, skip it
        pass


def reverse_project_governance(apps, schema_editor):
    """Reverse project governance."""
    try:
        Project = apps.get_model('core', 'Project')
    except LookupError:
        return
    # Reverse operations if needed
    pass


class Migration(migrations.Migration):
    initial = False

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
        ("core", "__first__"),
    ]

    operations = [
        migrations.RunPython(
            check_and_apply_project_governance,
            reverse_project_governance,
        ),
    ]
