from rest_framework.permissions import BasePermission, SAFE_METHODS


class IsWebAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.groups.filter(name="Web Admin").exists()


class IsSales(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.groups.filter(name="Sales").exists()

    def has_object_permission(self, request, view, obj):
        owner = getattr(obj, "customer", None)
        if owner and hasattr(owner, "assigned_to_id"):
            return getattr(owner, "assigned_to_id") == request.user.id
        return request.method in SAFE_METHODS


class IsCompliance(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.groups.filter(name="Compliance").exists()


class IsFinance(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.groups.filter(name="Finance").exists()


class IsOps(BasePermission):
    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.groups.filter(name="Ops").exists()


