from rest_framework import serializers

from core.models import (
    Role,
    Scope,
    UserRoleAssignment,
    UserScopeAssignment,
    RevokedToken,
    SharedSecretRotation,
    User,
)


class RoleSerializer(serializers.ModelSerializer):
    class Meta:
        model = Role
        fields = ["id", "name", "description", "is_system"]


class ScopeSerializer(serializers.ModelSerializer):
    class Meta:
        model = Scope
        fields = ["id", "scope_type", "ref_id", "name"]


class UserRoleAssignmentSerializer(serializers.ModelSerializer):
    staff_user_email = serializers.EmailField(source="staff_user.email", read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True)

    class Meta:
        model = UserRoleAssignment
        fields = ["id", "staff_user", "staff_user_email", "role", "role_name", "expires_at", "approved_at"]


class UserScopeAssignmentSerializer(serializers.ModelSerializer):
    staff_user_email = serializers.EmailField(source="staff_user.email", read_only=True)
    scope_name = serializers.CharField(source="scope.name", read_only=True)
    role_name = serializers.CharField(source="role.name", read_only=True)

    class Meta:
        model = UserScopeAssignment
        fields = ["id", "staff_user", "staff_user_email", "scope", "scope_name", "role", "role_name", "approved_at"]


class TokenRevokeSerializer(serializers.ModelSerializer):
    staff_user_email = serializers.EmailField(source="staff_user.email", read_only=True)

    class Meta:
        model = RevokedToken
        fields = ["id", "staff_user", "staff_user_email", "jti", "revoked_at", "reason"]
        read_only_fields = ["revoked_at"]


class SecretRotationSerializer(serializers.ModelSerializer):
    rotated_by_email = serializers.EmailField(source="rotated_by.email", read_only=True)

    class Meta:
        model = SharedSecretRotation
        fields = ["id", "secret_name", "rotation_status", "rotated_at", "rotated_by", "rotated_by_email"]
        read_only_fields = ["rotated_at"]


class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ["id", "email", "first_name", "last_name", "status", "dept", "county", "is_staff"]
