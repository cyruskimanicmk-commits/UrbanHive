from rest_framework import viewsets, permissions, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from .models import Project, Parcel, Plot
from .serializers import ProjectSerializer, ParcelSerializer, PlotSerializer


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Project.objects.filter(is_active=True).only(
        "id", "name", "slug", "county", "sub_county", "ward", "latitude", "longitude", "is_active", "created_at"
    ).order_by("-created_at")
    serializer_class = ProjectSerializer
    # Public read allowed; admin/auth required for unsafe methods (none exposed here).
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "county", "sub_county", "ward"]


class ParcelViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = (
        Parcel.objects.select_related("locality")
        .only(
            "id",
            "public_id",
            "title_deed_number",
            "locality__id",
            "locality__name",
            "size_acres",
            "price_kes",
            "tenure",
            "availability_status",
            "beaconed",
            "has_title_deed",
            "created_at",
        )
        .order_by("title_deed_number")
    )
    serializer_class = ParcelSerializer
    # Public read allowed; admin/auth required for unsafe methods (none exposed here).
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["availability_status", "tenure", "locality"]
    search_fields = ["title_deed_number"]


class PlotViewSet(viewsets.ModelViewSet):
    """
    Plot management with guarded transitions.
    """

    queryset = Plot.objects.select_related("project", "project__parcel").order_by("project__name", "plot_number")
    serializer_class = PlotSerializer
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = {
        "project": ["exact"],
        "status": ["exact", "in"],
        "listing_readiness_gate_passed": ["exact"],
    }
    search_fields = ["plot_number", "project__name"]
    ordering_fields = ["plot_number", "status", "updated_at"]

    def get_permissions(self):
        if self.action in ["list", "retrieve"]:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAuthenticated, ScopedProjectPermission]
        return [perm() for perm in permission_classes]

    @action(detail=True, methods=["post"])
    def transition(self, request, pk=None):
        """
        Transition plot status with validation and audit trail.
        """
        plot = self.get_object()
        new_status = request.data.get("new_status")
        reason = request.data.get("reason", "")

        if not new_status:
            return Response({"detail": "new_status is required"}, status=status.HTTP_400_BAD_REQUEST)

        try:
            plot.transition_to(new_status=new_status, user=request.user, reason=reason)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=status.HTTP_400_BAD_REQUEST)

        serializer = self.get_serializer(plot)
        return Response(serializer.data, status=status.HTTP_200_OK)


class ScopedProjectPermission(permissions.BasePermission):
    """
    Minimal scoped RBAC: user must be staff and, if provided, county scope must match plot.project.county.
    """

    message = "Insufficient permissions for this project scope."

    def has_object_permission(self, request, view, obj):
        if not request.user.is_staff:
            return False
        scope_county = request.data.get("scope_county") or request.query_params.get("scope_county")
        if scope_county:
            return getattr(obj.project, "county", None) == scope_county
        return True

    def has_permission(self, request, view):
        return request.user and request.user.is_authenticated and request.user.is_staff

