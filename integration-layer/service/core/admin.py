"""Admin registrations for integration-layer core IAM models."""
from django.contrib import admin

from core.models import (
    User,
    Role,
    Permission,
    UserRoleAssignment,
    UserScopeAssignment,
    Scope,
    AccessReview,
    RevokedToken,
    SharedSecretRotation,
)


@admin.register(User)
class UserAdmin(admin.ModelAdmin):
    list_display = ("email", "status", "is_staff", "created_at")
    search_fields = ("email", "first_name", "last_name")
    list_filter = ("status", "is_staff")


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = ("name", "is_system")
    search_fields = ("name", "description")
    filter_horizontal = ("permissions",)


@admin.register(Permission)
class PermissionAdmin(admin.ModelAdmin):
    list_display = ("name", "codename")
    search_fields = ("name", "codename")


@admin.register(Scope)
class ScopeAdmin(admin.ModelAdmin):
    list_display = ("scope_type", "name", "ref_id")
    search_fields = ("name", "ref_id")
    list_filter = ("scope_type",)


@admin.register(UserRoleAssignment)
class UserRoleAssignmentAdmin(admin.ModelAdmin):
    list_display = ("staff_user", "role", "expires_at", "approved_at")
    list_filter = ("role",)
    search_fields = ("staff_user__email",)


@admin.register(UserScopeAssignment)
class UserScopeAssignmentAdmin(admin.ModelAdmin):
    list_display = ("staff_user", "scope", "role", "approved_at")
    list_filter = ("scope__scope_type",)
    search_fields = ("staff_user__email", "scope__name")


@admin.register(AccessReview)
class AccessReviewAdmin(admin.ModelAdmin):
    list_display = ("reviewer", "scope", "completed_at")
    list_filter = ("completed_at",)


@admin.register(RevokedToken)
class RevokedTokenAdmin(admin.ModelAdmin):
    list_display = ("jti", "staff_user", "revoked_at", "reason")
    search_fields = ("jti", "staff_user__email")


@admin.register(SharedSecretRotation)
class SharedSecretRotationAdmin(admin.ModelAdmin):
    list_display = ("secret_name", "rotation_status", "rotated_at", "rotated_by")
    list_filter = ("rotation_status",)
    search_fields = ("secret_name",)
