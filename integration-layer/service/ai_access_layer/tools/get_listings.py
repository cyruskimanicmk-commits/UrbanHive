from typing import Dict, List, Any, Optional
from django.contrib.auth import get_user_model
from django.db.models import Q
from properties.models import Listing  # Assuming this exists
from .base_tool import BaseTool

User = get_user_model()


class GetListingsTool(BaseTool):
    """
    Tool for retrieving property listings with RBAC and field masking.
    Returns only active, visible listings that user is permitted to see.
    """

    name = "get_listings"
    description = "Retrieve property listings with filtering and search capabilities"
    requires_offline_support = True

    parameter_schema = {
        'type': 'object',
        'properties': {
            'limit': {
                'type': 'integer',
                'minimum': 1,
                'maximum': 100,
                'default': 50,
            },
            'offset': {
                'type': 'integer',
                'minimum': 0,
                'default': 0,
            },
            'filters': {
                'type': 'object',
                'properties': {
                    'county': {'type': 'string'},
                    'locality': {'type': 'string'},
                    'project_id': {'type': 'string'},
                    'status': {'type': 'string'},
                    'price_min': {'type': 'number'},
                    'price_max': {'type': 'number'},
                    'property_type': {'type': 'string'},
                },
            },
            'sort_by': {
                'type': 'string',
                'enum': ['price', 'created_at', 'updated_at', 'county'],
                'default': 'created_at',
            },
            'sort_order': {
                'type': 'string',
                'enum': ['asc', 'desc'],
                'default': 'desc',
            },
        },
        'required': [],
    }

    return_schema = {
        'type': 'array',
        'items': {
            'type': 'object',
            'properties': {
                'id': {'type': 'string'},
                'title': {'type': 'string'},
                'county': {'type': 'string'},
                'locality': {'type': 'string'},
                'price': {'type': 'number'},
                'property_type': {'type': 'string'},
                'status': {'type': 'string'},
                'created_at': {'type': 'string'},
                'updated_at': {'type': 'string'},
                'project_id': {'type': 'string'},
                'visibility': {'type': 'string'},
            },
        },
    }

    def execute(
        self,
        parameters: Dict[str, Any],
        user: User,
        context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute the get listings tool.

        Args:
            parameters: Tool parameters
            user: User executing the tool
            context: Execution context

        Returns:
            Dict with listings data
        """
        # Check offline mode
        context = context or {}
        if context.get('is_offline'):
            return self.handle_offline_mode(parameters, user, context)

        # Extract parameters
        limit = parameters.get('limit', 50)
        offset = parameters.get('offset', 0)
        filters = parameters.get('filters', {})
        sort_by = parameters.get('sort_by', 'created_at')
        sort_order = parameters.get('sort_order', 'desc')

        # Build queryset
        queryset = self._build_queryset(user, filters, context)

        # Apply sorting
        ordering = f"{'-' if sort_order == 'desc' else ''}{sort_by}"
        queryset = queryset.order_by(ordering)

        # Apply pagination
        queryset = queryset[offset:offset + limit]

        # Convert to dict
        listings_data = []
        for listing in queryset:
            listings_data.append(self._serialize_listing(listing))

        return self.format_response(listings_data, user, context)

    def _build_queryset(
        self, user: User, filters: Dict[str, Any], context: Dict[str, Any]
    ):
        """
        Build the queryset with filters and security constraints.

        Args:
            user: User executing the query
            filters: User-provided filters
            context: Execution context with scope filters

        Returns:
            Filtered queryset
        """
        # Start with base queryset - only active, visible listings
        queryset = Listing.objects.filter(
            is_active=True,
            visibility__in=['public', 'internal']  # Exclude archived
        )

        # Apply user scope filters from context
        scope_filters = context.get('scope_filters', {})
        listing_filters = scope_filters.get('get_listings', {})

        if listing_filters.get('project_id__in'):
            queryset = queryset.filter(project_id__in=listing_filters['project_id__in'])

        if listing_filters.get('county__in'):
            queryset = queryset.filter(county__in=listing_filters['county__in'])

        # Apply user-provided filters
        if filters.get('county'):
            queryset = queryset.filter(county__icontains=filters['county'])

        if filters.get('locality'):
            queryset = queryset.filter(locality__icontains=filters['locality'])

        if filters.get('project_id'):
            queryset = queryset.filter(project_id=filters['project_id'])

        if filters.get('status'):
            queryset = queryset.filter(status=filters['status'])

        if filters.get('price_min') is not None:
            queryset = queryset.filter(price__gte=filters['price_min'])

        if filters.get('price_max') is not None:
            queryset = queryset.filter(price__lte=filters['price_max'])

        if filters.get('property_type'):
            queryset = queryset.filter(property_type=filters['property_type'])

        return queryset

    def _serialize_listing(self, listing) -> Dict[str, Any]:
        """
        Serialize listing object to dict.

        Args:
            listing: Listing model instance

        Returns:
            Serialized listing data
        """
        return {
            'id': str(listing.id),
            'title': listing.title,
            'county': listing.county,
            'locality': listing.locality,
            'price': float(listing.price) if listing.price else None,
            'property_type': listing.property_type,
            'status': listing.status,
            'created_at': listing.created_at.isoformat() if listing.created_at else None,
            'updated_at': listing.updated_at.isoformat() if listing.updated_at else None,
            'project_id': str(listing.project_id) if listing.project_id else None,
            'visibility': listing.visibility,
        }

    def _get_minimum_fields(self) -> List[str]:
        """
        Get minimum fields for listings responses.

        Returns:
            List of field names
        """
        return [
            'id', 'title', 'county', 'locality', 'price',
            'property_type', 'status', 'created_at'
        ]

    def _get_record_type(self) -> str:
        """
        Get record type for listings.

        Returns:
            Record type string
        """
        return 'listings'
