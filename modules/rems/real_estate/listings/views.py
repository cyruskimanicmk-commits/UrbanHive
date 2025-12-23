from django.db.models import Q, Case, When, Value
from rest_framework import viewsets, status, filters, permissions, serializers
from rest_framework.decorators import action
from rest_framework.response import Response
from rest_framework.pagination import PageNumberPagination
from django_filters.rest_framework import DjangoFilterBackend
from .models import (
    Category,
    SubCategory,
    Location,
    Listing,
    ListingMedia,
    ListingPriceHistory,
    ListingStatusHistory,
    PaymentPlan,
    ListingPaymentPlan,
    DemandScore,
    InventoryItem,
)
from .serializers import (
    CategorySerializer,
    SubCategorySerializer,
    LocationSerializer,
    ListingSerializer,
    ListingCreateUpdateSerializer,
    ListingMediaSerializer,
    PaymentPlanSerializer,
    ListingPaymentPlanSerializer,
    DemandScoreSerializer,
    ListingSearchSerializer,
    InventoryItemSerializer,
)

class StandardResultsSetPagination(PageNumberPagination):
    page_size = 20
    page_size_query_param = 'page_size'
    max_page_size = 100

class CategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for viewing categories."""
    queryset = Category.objects.all()
    serializer_class = CategorySerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name']

class SubCategoryViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for viewing subcategories."""
    serializer_class = SubCategorySerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['category']
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'category__name']
    
    def get_queryset(self):
        return SubCategory.objects.select_related('category').all()

class LocationViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for viewing locations."""
    serializer_class = LocationSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['level', 'parent']
    search_fields = ['name', 'gps_coordinates']
    ordering_fields = ['name', 'level']
    
    def get_queryset(self):
        return Location.objects.select_related('parent').all()

class InventoryItemViewSet(viewsets.ModelViewSet):
    """API endpoint for managing inventory items."""
    serializer_class = InventoryItemSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = ['tenure_type', 'location']
    search_fields = ['title_reference', 'metadata']
    ordering_fields = ['title_reference', 'created_at', 'updated_at', 'size_sqm']
    
    def get_queryset(self):
        return InventoryItem.objects.select_related('location').all()
    
    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAdminUser]
        return [permission() for permission in permission_classes]

class ListingViewSet(viewsets.ModelViewSet):
    """API endpoint for managing property listings."""
    queryset = Listing.objects.select_related("plot").prefetch_related(
        "media_files", "listingpaymentplan_set__payment_plan"
    )
    pagination_class = StandardResultsSetPagination
    filter_backends = [DjangoFilterBackend, filters.SearchFilter, filters.OrderingFilter]
    filterset_fields = {
        "status": ["exact", "in"],
        "category": ["exact"],
        "tenure": ["exact"],
        "price": ["gte", "lte", "exact"],
        "created_at": ["gte", "lte", "exact"],
    }
    search_fields = ["category", "tenure", "risk_profile"]
    ordering_fields = ["price", "created_at", "updated_at"]
    
    def get_serializer_class(self):
        if self.action in ['create', 'update', 'partial_update']:
            return ListingCreateUpdateSerializer
        return ListingSerializer

    def _record_status_change(self, listing, old_status, user):
        if old_status == listing.status:
            return
        ListingStatusHistory.objects.create(
            listing=listing,
            old_status=old_status,
            new_status=listing.status,
            changed_by=user,
            notes="Status updated via API",
            checklist_snapshot=listing.readiness_evidence,
        )

    def _record_price_change(self, listing, old_price, user):
        if old_price == listing.price:
            return
        ListingPriceHistory.objects.create(
            listing=listing,
            old_price=old_price,
            new_price=listing.price,
            changed_by=user,
            reason="Updated via API",
        )
    
    def get_queryset(self):
        queryset = self.queryset
        
        # Filter by plot location if provided (plot -> parcel -> locality)
        locality = self.request.query_params.get("locality")
        if locality:
            queryset = queryset.filter(plot__locality_id=locality)
        
        # Filter by size range if provided (plot size)
        min_size = self.request.query_params.get("min_size")
        if min_size:
            queryset = queryset.filter(plot__size_sqm__gte=min_size)
            
        max_size = self.request.query_params.get("max_size")
        if max_size:
            queryset = queryset.filter(plot__size_sqm__lte=max_size)
        
        # Only show published listings (and available plots) to non-staff users
        if not self.request.user.is_staff:
            queryset = queryset.filter(status=Listing.Status.PUBLISHED, plot__status="available")
            
        # Annotate with demand score if needed
        if self.action == 'list':
            queryset = queryset.annotate(
                demand_score_value=Case(
                    When(demand_score__isnull=False, then='demand_score__score'),
                    default=Value(0.0),
                    output_field=serializers.FloatField()
                )
            )
            
        return queryset

    def perform_create(self, serializer):
        listing = serializer.save(created_by=self.request.user)
        self._record_status_change(listing, old_status=None, user=self.request.user)

    def perform_update(self, serializer):
        listing = self.get_object()
        old_status = listing.status
        old_price = listing.price

        incoming_status = serializer.validated_data.get("status", old_status)
        # Guard: publishing must go through publish action with gate checks
        if incoming_status == Listing.Status.PUBLISHED:
            raise serializers.ValidationError(
                {"status": "Use the publish action to publish a listing after approvals."}
            )

        updated_listing = serializer.save()
        self._record_status_change(updated_listing, old_status, self.request.user)
        self._record_price_change(updated_listing, old_price, self.request.user)
    
    def get_permissions(self):
        """
        Instantiates and returns the list of permissions that this view requires.
        """
        if self.action in ['list', 'retrieve', 'search']:
            permission_classes = [permissions.IsAuthenticated]
        elif self.action in ['create']:
            permission_classes = [permissions.IsAuthenticated]
        elif self.action in ['update', 'partial_update', 'destroy']:
            permission_classes = [permissions.IsAdminUser]
        else:
            permission_classes = [permissions.IsAdminUser]
        return [permission() for permission in permission_classes]
    
    def perform_create(self, serializer):
        # Set the created_by field to the current user
        serializer.save(created_by=self.request.user)
    
    @action(detail=False, methods=['post'])
    def search(self, request):
        """Advanced search endpoint for listings."""
        serializer = ListingSearchSerializer(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
        
        data = serializer.validated_data
        queryset = self.get_queryset()
        
        # Apply filters from the search query
        if 'query' in data and data['query']:
            queryset = queryset.filter(
                Q(category__icontains=data['query']) |
                Q(risk_profile__icontains=data['query'])
            )
            
        if 'category' in data and data['category']:
            queryset = queryset.filter(category__iexact=data['category'])
            
        if 'location' in data and data['location']:
            queryset = queryset.filter(plot__locality_id=data['location'])
            
        if 'min_price' in data and data['min_price'] is not None:
            queryset = queryset.filter(price__gte=data['min_price'])
            
        if 'max_price' in data and data['max_price'] is not None:
            queryset = queryset.filter(price__lte=data['max_price'])
            
        if 'min_size' in data and data['min_size'] is not None:
            queryset = queryset.filter(plot__size_sqm__gte=data['min_size'])
            
        if 'max_size' in data and data['max_size'] is not None:
            queryset = queryset.filter(plot__size_sqm__lte=data['max_size'])
            
        if 'tenure_type' in data and data['tenure_type']:
            queryset = queryset.filter(tenure__iexact=data['tenure_type'])
        
        # Order by demand score by default
        queryset = queryset.order_by('-demand_score_value', '-created_at')
        
        # Paginate the results
        page = self.paginate_queryset(queryset)
        if page is not None:
            serializer = self.get_serializer(page, many=True)
            return self.get_paginated_response(serializer.data)
            
        serializer = self.get_serializer(queryset, many=True)
        return Response(serializer.data)
    
    @action(detail=True, methods=["post"])
    def publish(self, request, pk=None):
        """Publish a listing with gate checks."""
        listing = self.get_object()

        if not request.user.has_perm("listings.publish_listing"):
            return Response(
                {"detail": "You do not have permission to publish listings."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if not listing.plot.listing_readiness_gate_passed:
            return Response(
                {"detail": "Plot has not passed listing readiness gate."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if listing.status != Listing.Status.APPROVED:
            return Response(
                {"detail": "Listing must be approved before publishing."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        old_status = listing.status
        listing.status = Listing.Status.PUBLISHED
        listing.save(update_fields=["status", "updated_at"])

        ListingStatusHistory.objects.create(
            listing=listing,
            old_status=old_status,
            new_status=Listing.Status.PUBLISHED,
            changed_by=request.user,
            notes="Published listing",
            checklist_snapshot=listing.readiness_evidence,
        )

        serializer = self.get_serializer(listing)
        return Response(serializer.data)

class ListingMediaViewSet(viewsets.ModelViewSet):
    """API endpoint for managing listing media."""
    serializer_class = ListingMediaSerializer
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return ListingMedia.objects.filter(listing_id=self.kwargs['listing_pk'])
    
    def perform_create(self, serializer):
        # Associate the media with the listing
        serializer.save(listing_id=self.kwargs['listing_pk'])
        
        # If this is the first media item, make it primary
        listing = Listing.objects.get(pk=self.kwargs['listing_pk'])
        if not listing.media_files.filter(is_primary=True).exists():
            media = serializer.instance
            media.is_primary = True
            media.save()

class PaymentPlanViewSet(viewsets.ModelViewSet):
    """API endpoint for managing payment plans."""
    queryset = PaymentPlan.objects.all()
    serializer_class = PaymentPlanSerializer
    pagination_class = StandardResultsSetPagination
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['name', 'description']
    ordering_fields = ['name', 'created_at']
    
    def get_permissions(self):
        """
        Only allow admin users to modify payment plans.
        """
        if self.action in ['list', 'retrieve']:
            permission_classes = [permissions.IsAuthenticated]
        else:
            permission_classes = [permissions.IsAdminUser]
        return [permission() for permission in permission_classes]

class ListingPaymentPlanViewSet(viewsets.ModelViewSet):
    """API endpoint for managing listing payment plans."""
    serializer_class = ListingPaymentPlanSerializer
    pagination_class = StandardResultsSetPagination
    
    def get_queryset(self):
        return ListingPaymentPlan.objects.filter(listing_id=self.kwargs['listing_pk'])
    
    def perform_create(self, serializer):
        # Associate the payment plan with the listing
        serializer.save(listing_id=self.kwargs['listing_pk'])

class DemandScoreViewSet(viewsets.ReadOnlyModelViewSet):
    """API endpoint for viewing demand scores."""
    serializer_class = DemandScoreSerializer
    
    def get_queryset(self):
        return DemandScore.objects.filter(listing_id=self.kwargs['listing_pk'])
    
    @action(detail=False, methods=['get'])
    def leaderboard(self, request, listing_pk=None):
        """Get a leaderboard of listings by demand score."""
        limit = int(request.query_params.get('limit', 10))
        location = request.query_params.get('location')
        category = request.query_params.get('category')
        
        queryset = Listing.objects.filter(status='published')
        
        if location:
            queryset = queryset.filter(inventory__location_id=location)
            
        if category:
            queryset = queryset.filter(category__name__iexact=category)
        
        # Get top listings by demand score
        listings = queryset.select_related('inventory', 'category').prefetch_related('media_files')\
            .annotate(score=Case(
                When(demand_score__isnull=False, then='demand_score__score'),
                default=Value(0.0),
                output_field=serializers.FloatField()
            ))\
            .order_by('-score')[:limit]
        
        serializer = ListingSerializer(listings, many=True)
        return Response(serializer.data)
