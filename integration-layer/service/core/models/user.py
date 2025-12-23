"""
User, Role, and Permission models for RBAC.
"""
import uuid
from django.db import models
from django.contrib.auth.models import AbstractBaseUser, BaseUserManager, PermissionsMixin


class UserManager(BaseUserManager):
    """Custom user manager."""
    
    def create_user(self, email, password=None, **extra_fields):
        if not email:
            raise ValueError("The Email field must be set")
        email = self.normalize_email(email)
        user = self.model(email=email, **extra_fields)
        user.set_password(password)
        user.save(using=self._db)
        return user
    
    def create_superuser(self, email, password=None, **extra_fields):
        extra_fields.setdefault("is_staff", True)
        extra_fields.setdefault("is_superuser", True)
        
        if extra_fields.get("is_staff") is not True:
            raise ValueError("Superuser must have is_staff=True.")
        if extra_fields.get("is_superuser") is not True:
            raise ValueError("Superuser must have is_superuser=True.")
        
        return self.create_user(email, password, **extra_fields)


class User(AbstractBaseUser, PermissionsMixin):
    """Custom user model with email as username."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    email = models.EmailField(unique=True, db_index=True)
    first_name = models.CharField(max_length=150, blank=True)
    last_name = models.CharField(max_length=150, blank=True)
    status = models.CharField(
        max_length=20,
        choices=[("active", "Active"), ("disabled", "Disabled"), ("pending_mfa", "Pending MFA")],
        default="active",
    )
    dept = models.CharField(max_length=100, blank=True)
    county = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    # Override PermissionsMixin fields to avoid conflicts with accounts.CustomUser
    groups = models.ManyToManyField(
        'auth.Group',
        verbose_name='groups',
        blank=True,
        help_text='The groups this user belongs to. A user will get all permissions granted to each of their groups.',
        related_name='core_user_set',
        related_query_name='core_user',
    )
    user_permissions = models.ManyToManyField(
        'auth.Permission',
        verbose_name='user permissions',
        blank=True,
        help_text='Specific permissions for this user.',
        related_name='core_user_set',
        related_query_name='core_user',
    )
    
    objects = UserManager()
    
    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = []
    
    class Meta:
        app_label = "core"
        db_table = "users"
        indexes = [
            models.Index(fields=["email"]),
        ]
    
    def __str__(self):
        return self.email
    
    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}".strip()


class Permission(models.Model):
    """Permission model for RBAC."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True, db_index=True)
    codename = models.CharField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        app_label = "core"
        db_table = "permissions"
        ordering = ["name"]
    
    def __str__(self):
        return self.name


class Role(models.Model):
    """Role model for RBAC."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=100, unique=True, db_index=True)
    description = models.TextField(blank=True)
    permissions = models.ManyToManyField(Permission, related_name="roles", blank=True)
    is_system = models.BooleanField(default=False)  # System roles cannot be deleted
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        app_label = "core"
        db_table = "roles"
        ordering = ["name"]
    
    def __str__(self):
        return self.name


class UserRole(models.Model):
    """Many-to-many relationship between User and Role."""
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="user_roles")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_roles")
    assigned_at = models.DateTimeField(auto_now_add=True)
    assigned_by = models.ForeignKey(
        User,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="assigned_roles"
    )
    
    class Meta:
        app_label = "core"
        db_table = "user_roles"
        unique_together = [["user", "role"]]
        indexes = [
            models.Index(fields=["user", "role"]),
        ]
    
    def __str__(self):
        return f"{self.user.email} - {self.role.name}"


class Scope(models.Model):
    """Data scope for county/project/department."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    scope_type = models.CharField(
        max_length=20, choices=[("county", "County"), ("project", "Project"), ("department", "Department")]
    )
    ref_id = models.CharField(max_length=100)
    name = models.CharField(max_length=255)

    class Meta:
        app_label = "core"
        db_table = "scopes"

    def __str__(self):
        return f"{self.scope_type}:{self.name}"


class UserRoleAssignment(models.Model):
    """Role assignment with approval and expiry."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="role_assignments")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="user_assignments")
    expires_at = models.DateTimeField(null=True, blank=True)
    approved_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_role_assignments"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "core"
        db_table = "user_role_assignments"
        indexes = [models.Index(fields=["staff_user", "role", "expires_at"], name="ura_user_role_idx")]


class UserScopeAssignment(models.Model):
    """Scope assignment tied to a role."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="scope_assignments")
    scope = models.ForeignKey(Scope, on_delete=models.CASCADE, related_name="user_assignments")
    role = models.ForeignKey(Role, on_delete=models.CASCADE, related_name="scope_assignments")
    approved_by = models.ForeignKey(
        User, null=True, blank=True, on_delete=models.SET_NULL, related_name="approved_scope_assignments"
    )
    approved_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        app_label = "core"
        db_table = "user_scope_assignments"
        indexes = [models.Index(fields=["staff_user", "scope"], name="usa_user_scope_idx")]


class AccessReview(models.Model):
    """Periodic access review."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    reviewer = models.ForeignKey(User, on_delete=models.CASCADE, related_name="access_reviews")
    scope = models.ForeignKey(Scope, null=True, blank=True, on_delete=models.SET_NULL, related_name="access_reviews")
    completed_at = models.DateTimeField(null=True, blank=True)
    result = models.JSONField(default=dict, blank=True)

    class Meta:
        app_label = "core"
        db_table = "access_reviews"


class RevokedToken(models.Model):
    """Revoked JWTs (by jti)."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    staff_user = models.ForeignKey(User, on_delete=models.CASCADE, related_name="revoked_tokens")
    jti = models.CharField(max_length=255, unique=True)
    revoked_at = models.DateTimeField(auto_now_add=True)
    reason = models.CharField(max_length=255, blank=True)

    class Meta:
        app_label = "core"
        db_table = "revoked_tokens"


class SharedSecretRotation(models.Model):
    """Rotation workflow for shared secrets."""

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    secret_name = models.CharField(max_length=100)
    rotation_status = models.CharField(
        max_length=20, choices=[("pending", "Pending"), ("completed", "Completed"), ("failed", "Failed")], default="pending"
    )
    rotated_at = models.DateTimeField(auto_now_add=True)
    rotated_by = models.ForeignKey(User, on_delete=models.CASCADE, related_name="secret_rotations")

    class Meta:
        app_label = "core"
        db_table = "shared_secret_rotations"





