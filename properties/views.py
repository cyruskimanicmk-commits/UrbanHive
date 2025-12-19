from rest_framework import viewsets, permissions, filters
from django_filters.rest_framework import DjangoFilterBackend
from .models import Project, Parcel, SiteVisit
from .serializers import ProjectSerializer, ParcelSerializer, SiteVisitSerializer


class ProjectViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Project.objects.filter(is_active=True).order_by("-created_at")
    serializer_class = ProjectSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [filters.SearchFilter]
    search_fields = ["name", "county", "sub_county", "ward"]


class ParcelViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Parcel.objects.select_related("project").order_by("project__name", "parcel_number")
    serializer_class = ParcelSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter]
    filterset_fields = ["project", "availability_status", "tenure", "project__county"]
    search_fields = ["parcel_number", "title_number"]


class SiteVisitViewSet(viewsets.ModelViewSet):
    queryset = SiteVisit.objects.select_related("project", "lead")
    serializer_class = SiteVisitSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "delete"]


