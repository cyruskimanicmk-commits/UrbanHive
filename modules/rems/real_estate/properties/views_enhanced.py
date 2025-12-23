"""
Enhanced website search views with map filtering, price/size filters, and availability states.
"""
from rest_framework import viewsets, permissions, filters, status
from rest_framework.decorators import action
from rest_framework.response import Response
from django_filters.rest_framework import DjangoFilterBackend
from django.db.models import Q, DecimalField
from django.db.models.functions import Coalesce
from .models import Project, Parcel, SiteVisit
from .serializers import ProjectSerializer, ParcelSerializer, SiteVisitSerializer
from core.models.land_assets import Plot
from core.models.inventory_pricing import PlotInventory, InventoryStatus
from core.services.demand_ranking_service import DemandRankingService
from core.models.demand_ranking import DemandScore


class EnhancedProjectViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Enhanced project viewset with location search, map filtering, and demand ranking.
    """
    queryset = Project.objects.filter(is_active=True).order_by("-created_at")
    serializer_class = ProjectSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    search_fields = ["name", "county", "sub_county", "ward"]
    filterset_fields = ["county", "sub_county", "ward"]
    ordering_fields = ["created_at", "name"]
    ordering = ["-created_at"]
    
    @action(detail=False, methods=["get"])
    def search_by_location(self, request):
        """
        Fast location search with map filtering.
        Supports location name, coordinates, and radius.
        """
        location = request.query_params.get("location", "")
        lat = request.query_params.get("lat")
        lng = request.query_params.get("lng")
        radius_km = float(request.query_params.get("radius_km", 10))
        
        queryset = self.get_queryset()
        
        # Location name search
        if location:
            queryset = queryset.filter(
                Q(county__icontains=location) |
                Q(sub_county__icontains=location) |
                Q(ward__icontains=location) |
                Q(name__icontains=location)
            )
        
        # Map-based filtering (if coordinates provided)
        if lat and lng:
            # Simple bounding box filter (for production, use PostGIS for proper distance)
            lat_min = float(lat) - (radius_km / 111.0)  # ~111 km per degree
            lat_max = float(lat) + (radius_km / 111.0)
            lng_min = float(lng) - (radius_km / (111.0 * abs(float(lat))))
            lng_max = float(lng) + (radius_km / (111.0 * abs(float(lat))))
            
            queryset = queryset.filter(
                latitude__gte=lat_min,
                latitude__lte=lat_max,
                longitude__gte=lng_min,
                longitude__lte=lng_max
            )
        
        # Apply demand ranking
        queryset = self._apply_demand_ranking(queryset)
        
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    def _apply_demand_ranking(self, queryset):
        """Apply demand ranking to queryset."""
        # Get demand scores for projects
        project_ids = list(queryset.values_list("id", flat=True))
        from django.contrib.contenttypes.models import ContentType
        
        content_type = ContentType.objects.get_for_model(Project)
        demand_scores = DemandScore.objects.filter(
            content_type=content_type,
            object_id__in=project_ids
        ).order_by("-normalized_score")
        
        # Create mapping
        score_map = {str(score.object_id): score.normalized_score for score in demand_scores}
        
        # Sort queryset by demand score
        queryset_list = list(queryset)
        queryset_list.sort(
            key=lambda p: score_map.get(str(p.id), 0),
            reverse=True
        )
        
        return queryset_list


class EnhancedParcelViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Enhanced parcel viewset with price/size filters, availability states, and title reference display.
    """
    queryset = Parcel.objects.select_related("project").order_by("project__name", "parcel_number")
    serializer_class = ParcelSerializer
    permission_classes = [permissions.AllowAny]
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ["project", "tenure", "project__county"]
    search_fields = ["parcel_number", "title_number", "project__name"]
    ordering_fields = ["price_kes", "acreage", "size_sqm", "created_at"]
    ordering = ["-created_at"]
    
    def get_queryset(self):
        """Filter by availability and apply price/size filters."""
        queryset = super().get_queryset()
        
        # Availability filter
        availability = self.request.query_params.get("availability")
        if availability:
            # Map to inventory status if using PlotInventory
            queryset = queryset.filter(
                plots__inventory__status=availability
            ).distinct()
        
        # Price range filter
        min_price = self.request.query_params.get("min_price")
        max_price = self.request.query_params.get("max_price")
        if min_price:
            queryset = queryset.filter(price_kes__gte=min_price)
        if max_price:
            queryset = queryset.filter(price_kes__lte=max_price)
        
        # Size range filter
        min_size = self.request.query_params.get("min_size_sqm")
        max_size = self.request.query_params.get("max_size_sqm")
        if min_size:
            queryset = queryset.filter(size_sqm__gte=min_size)
        if max_size:
            queryset = queryset.filter(size_sqm__lte=max_size)
        
        # Only show publicly listed parcels (listing readiness gate passed)
        queryset = queryset.filter(
            plots__is_publicly_listed=True
        ).distinct()
        
        return queryset
    
    @action(detail=True, methods=["get"])
    def title_details(self, request, pk=None):
        """
        Get title reference, registry section, and minimum details for official search request.
        """
        parcel = self.get_object()
        
        return Response({
            "title_number": parcel.title_number,
            "registry_section": "",  # Add if available in model
            "parcel_number": parcel.parcel_number,
            "project_name": parcel.project.name,
            "county": parcel.project.county,
            "sub_county": parcel.project.sub_county,
            "ward": parcel.project.ward,
            "tenure": parcel.tenure,
            "has_title_deed": parcel.has_title_deed,
        })
    
    @action(detail=False, methods=["get"])
    def compare(self, request):
        """
        Compare multiple parcels.
        """
        parcel_ids = request.query_params.getlist("ids")
        if not parcel_ids:
            return Response(
                {"error": "ids parameter required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        parcels = self.get_queryset().filter(id__in=parcel_ids)
        serializer = self.get_serializer(parcels, many=True)
        
        return Response({
            "parcels": serializer.data,
            "count": len(parcels)
        })


class SiteVisitViewSet(viewsets.ModelViewSet):
    """ViewSet for site visits."""
    queryset = SiteVisit.objects.select_related("project", "lead")
    serializer_class = SiteVisitSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ["get", "post", "delete"]





