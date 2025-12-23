from django.conf import settings
from django.db import migrations, models
import django.db.models.deletion
import uuid


class Migration(migrations.Migration):
    initial = False

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.AddField(
            model_name="user",
            name="status",
            field=models.CharField(
                choices=[("active", "Active"), ("disabled", "Disabled"), ("pending_mfa", "Pending MFA")],
                default="active",
                max_length=20,
            ),
        ),
        migrations.AddField(
            model_name="user",
            name="dept",
            field=models.CharField(max_length=100, blank=True),
        ),
        migrations.AddField(
            model_name="user",
            name="county",
            field=models.CharField(max_length=100, blank=True),
        ),
        migrations.CreateModel(
            name="ExternalIdentity",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("idp_provider", models.CharField(max_length=50)),
                ("idp_sub", models.CharField(max_length=255)),
                ("mfa_enrolled_at", models.DateTimeField(null=True, blank=True)),
                ("device_enrolled_at", models.DateTimeField(null=True, blank=True)),
                (
                    "staff_user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="external_identities",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"db_table": "external_identities"},
        ),
        migrations.CreateModel(
            name="Scope",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("scope_type", models.CharField(max_length=20, choices=[("county", "County"), ("project", "Project"), ("department", "Department")])),
                ("ref_id", models.CharField(max_length=100)),
                ("name", models.CharField(max_length=255)),
            ],
            options={"db_table": "scopes"},
        ),
        migrations.CreateModel(
            name="UserRoleAssignment",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("expires_at", models.DateTimeField(null=True, blank=True)),
                ("approved_at", models.DateTimeField(null=True, blank=True)),
                (
                    "approved_by",
                    models.ForeignKey(
                        null=True,
                        blank=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="approved_role_assignments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "role",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="user_assignments",
                        to="core.role",
                    ),
                ),
                (
                    "staff_user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="role_assignments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"db_table": "user_role_assignments"},
        ),
        migrations.CreateModel(
            name="UserScopeAssignment",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("approved_at", models.DateTimeField(null=True, blank=True)),
                (
                    "approved_by",
                    models.ForeignKey(
                        null=True,
                        blank=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="approved_scope_assignments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "role",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="scope_assignments",
                        to="core.role",
                    ),
                ),
                (
                    "scope",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="user_assignments",
                        to="core.scope",
                    ),
                ),
                (
                    "staff_user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="scope_assignments",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"db_table": "user_scope_assignments"},
        ),
        migrations.CreateModel(
            name="AccessReview",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("completed_at", models.DateTimeField(null=True, blank=True)),
                ("result", models.JSONField(default=dict, blank=True)),
                (
                    "reviewer",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="access_reviews",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
                (
                    "scope",
                    models.ForeignKey(
                        null=True,
                        blank=True,
                        on_delete=django.db.models.deletion.SET_NULL,
                        related_name="access_reviews",
                        to="core.scope",
                    ),
                ),
            ],
            options={"db_table": "access_reviews"},
        ),
        migrations.CreateModel(
            name="RevokedToken",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("jti", models.CharField(max_length=255, unique=True)),
                ("revoked_at", models.DateTimeField(auto_now_add=True)),
                ("reason", models.CharField(max_length=255, blank=True)),
                (
                    "staff_user",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="revoked_tokens",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"db_table": "revoked_tokens"},
        ),
        migrations.CreateModel(
            name="SharedSecretRotation",
            fields=[
                ("id", models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False, serialize=False)),
                ("secret_name", models.CharField(max_length=100)),
                ("rotation_status", models.CharField(max_length=20, choices=[("pending", "Pending"), ("completed", "Completed"), ("failed", "Failed")], default="pending")),
                ("rotated_at", models.DateTimeField(auto_now_add=True)),
                (
                    "rotated_by",
                    models.ForeignKey(
                        on_delete=django.db.models.deletion.CASCADE,
                        related_name="secret_rotations",
                        to=settings.AUTH_USER_MODEL,
                    ),
                ),
            ],
            options={"db_table": "shared_secret_rotations"},
        ),
        migrations.AddIndex(
            model_name="userroleassignment",
            index=models.Index(fields=["staff_user", "role", "expires_at"], name="ura_user_role_idx"),
        ),
        migrations.AddIndex(
            model_name="userscopeassignment",
            index=models.Index(fields=["staff_user", "scope"], name="usa_user_scope_idx"),
        ),
    ]
