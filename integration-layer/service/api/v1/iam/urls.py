from django.urls import path

from . import views

urlpatterns = [
    path("roles/", views.RoleListCreateView.as_view(), name="iam-roles"),
    path("scopes/", views.ScopeListCreateView.as_view(), name="iam-scopes"),
    path("assignments/roles/", views.UserRoleAssignmentView.as_view(), name="iam-role-assignments"),
    path("assignments/scopes/", views.UserScopeAssignmentView.as_view(), name="iam-scope-assignments"),
    path("tokens/revoke/", views.TokenRevokeView.as_view(), name="iam-token-revoke"),
    path("secrets/rotate/", views.SecretRotationView.as_view(), name="iam-secret-rotate"),
]
