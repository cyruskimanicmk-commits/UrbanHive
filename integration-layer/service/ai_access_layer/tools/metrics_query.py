from typing import Dict, List, Any, Optional
from django.contrib.auth import get_user_model
from django.core.exceptions import PermissionDenied
from ..models import MetricsCatalog, MetricsSnapshot
from .base_tool import BaseTool

User = get_user_model()


class MetricsQueryTool(BaseTool):
    """
    Secured tool for querying analytics metrics.
    Applies RBAC to prevent employee/customer level data leaks.
    """

    name = "metrics_query"
    description = "Query predefined analytics metrics with RBAC enforcement"
    requires_offline_support = True

    parameter_schema = {
        'type': 'object',
        'properties': {
            'metric_names': {
                'type': 'array',
                'items': {'type': 'string'},
                'description': 'List of metric names to query',
            },
            'dimensions': {
                'type': 'object',
                'description': 'Dimension filters (county, locality, project, etc.)',
            },
            'time_range': {
                'type': 'object',
                'properties': {
                    'start_date': {'type': 'string', 'format': 'date'},
                    'end_date': {'type': 'string', 'format': 'date'},
                },
            },
            'include_trend': {
                'type': 'boolean',
                'default': False,
                'description': 'Include trend analysis',
            },
        },
        'required': ['metric_names'],
    }

    return_schema = {
        'type': 'array',
        'items': {
            'type': 'object',
            'properties': {
                'metric_name': {'type': 'string'},
                'display_name': {'type': 'string'},
                'value': {'type': 'number'},
                'dimensions': {'type': 'object'},
                'calculated_at': {'type': 'string'},
                'confidence_level': {'type': 'number'},
                'trend': {'type': 'object'},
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
        Execute metrics query with security checks.

        Args:
            parameters: Query parameters
            user: User executing the query
            context: Execution context

        Returns:
            Dict with metrics data
        """
        context = context or {}

        # Check offline mode
        if context.get('is_offline'):
            return self.handle_offline_mode(parameters, user, context)

        # Extract parameters
        metric_names = parameters.get('metric_names', [])
        dimensions = parameters.get('dimensions', {})
        time_range = parameters.get('time_range', {})
        include_trend = parameters.get('include_trend', False)

        # Security check: validate user can access these metrics
        allowed_metrics = self._get_allowed_metrics(user, context)
        requested_metrics = set(metric_names) if metric_names else set(allowed_metrics.keys())

        # Check for restricted metrics
        restricted_metrics = requested_metrics - set(allowed_metrics.keys())
        if restricted_metrics:
            raise PermissionDenied(
                f"Access denied to metrics: {', '.join(restricted_metrics)}"
            )

        # Query metrics
        metrics_data = []
        for metric_name in requested_metrics:
            metric_data = self._query_metric(
                metric_name, dimensions, time_range, include_trend, user, context
            )
            if metric_data:
                metrics_data.extend(metric_data)

        return self.format_response(metrics_data, user, context)

    def _get_allowed_metrics(self, user: User, context: Dict[str, Any]) -> Dict[str, str]:
        """
        Get metrics the user is allowed to access.

        Args:
            user: User making the request
            context: Execution context

        Returns:
            Dict of metric_name -> description
        """
        # Get user's role for access control
        user_role = context.get('user_role', 'sales_agent')

        # Define role-based access
        role_access = {
            'admin': [
                'lead_to_visit_rate', 'visit_to_reservation_rate', 'cleared_deposit_conversion',
                'overdue_installment_volume', 'reconciliation_breaks', 'approval_bottlenecks',
                'demand_ranking_drivers',
            ],
            'finance_officer': [
                'cleared_deposit_conversion', 'overdue_installment_volume', 'reconciliation_breaks',
                'approval_bottlenecks',
            ],
            'sales_agent': [
                'lead_to_visit_rate', 'visit_to_reservation_rate', 'demand_ranking_drivers',
            ],
            'marketing_manager': [
                'lead_to_visit_rate', 'demand_ranking_drivers', 'approval_bottlenecks',
            ],
        }

        allowed = role_access.get(user_role, [])

        # Get metric details from catalog
        metrics = {}
        for metric_name in allowed:
            try:
                metric = MetricsCatalog.objects.get(name=metric_name, is_active=True)
                metrics[metric_name] = metric.display_name
            except MetricsCatalog.DoesNotExist:
                continue

        return metrics

    def _query_metric(
        self,
        metric_name: str,
        dimensions: Dict[str, Any],
        time_range: Dict[str, Any],
        include_trend: bool,
        user: User,
        context: Dict[str, Any]
    ) -> List[Dict[str, Any]]:
        """
        Query a specific metric.

        Args:
            metric_name: Name of the metric
            dimensions: Dimension filters
            time_range: Time range filters
            include_trend: Whether to include trend data
            user: User making the query
            context: Execution context

        Returns:
            List of metric data points
        """
        try:
            metric = MetricsCatalog.objects.get(name=metric_name, is_active=True)
        except MetricsCatalog.DoesNotExist:
            return []

        # Apply dimension filters with security
        dimension_filters = self._build_dimension_filters(dimensions, user, context)

        # Query snapshots
        snapshots = MetricsSnapshot.objects.filter(
            metric=metric,
            **dimension_filters
        )

        # Apply time range if specified
        if time_range.get('start_date'):
            snapshots = snapshots.filter(
                calculated_at__date__gte=time_range['start_date']
            )
        if time_range.get('end_date'):
            snapshots = snapshots.filter(
                calculated_at__date__lte=time_range['end_date']
            )

        # Get most recent snapshots
        snapshots = snapshots.order_by('-calculated_at')[:10]  # Last 10 data points

        metrics_data = []
        for snapshot in snapshots:
            data_point = {
                'metric_name': metric.name,
                'display_name': metric.display_name,
                'value': float(snapshot.value),
                'dimensions': snapshot.dimension_values,
                'calculated_at': snapshot.calculated_at.isoformat(),
                'confidence_level': float(snapshot.confidence_level) if snapshot.confidence_level else None,
            }

            if include_trend:
                data_point['trend'] = self._calculate_trend(snapshot, snapshots)

            metrics_data.append(data_point)

        return metrics_data

    def _build_dimension_filters(
        self, dimensions: Dict[str, Any], user: User, context: Dict[str, Any]
    ) -> Dict[str, Any]:
        """
        Build secure dimension filters.

        Args:
            dimensions: User-provided dimensions
            user: User making the query
            context: Execution context

        Returns:
            Dict of filters to apply
        """
        filters = {}

        # Apply scope restrictions
        scope_filters = context.get('scope_filters', {}).get('metrics_query', {})

        # County restrictions
        allowed_counties = scope_filters.get('county__in', [])
        if allowed_counties:
            requested_county = dimensions.get('county')
            if requested_county and requested_county not in allowed_counties:
                raise PermissionDenied(f"Access denied to county: {requested_county}")

        # Prevent employee-level data access
        if dimensions.get('employee_id') or dimensions.get('user_id'):
            raise PermissionDenied("Employee-level metric queries not permitted")

        # Apply user-provided dimensions
        for dim_key, dim_value in dimensions.items():
            if dim_key in ['county', 'locality', 'project_id']:
                filters[f"dimension_values__{dim_key}"] = dim_value

        return filters

    def _calculate_trend(self, current_snapshot: MetricsSnapshot, all_snapshots) -> Dict[str, Any]:
        """
        Calculate trend information for a metric.

        Args:
            current_snapshot: Current snapshot
            all_snapshots: All snapshots for context

        Returns:
            Dict with trend information
        """
        # Simple trend calculation - compare with previous snapshot
        previous_snapshots = [s for s in all_snapshots
                            if s.calculated_at < current_snapshot.calculated_at]
        previous_snapshots.sort(key=lambda s: s.calculated_at, reverse=True)

        if not previous_snapshots:
            return {'direction': 'stable', 'change_percent': 0}

        previous = previous_snapshots[0]

        if previous.value == 0:
            change_percent = 0
        else:
            change_percent = ((current_snapshot.value - previous.value) / previous.value) * 100

        if change_percent > 5:
            direction = 'increasing'
        elif change_percent < -5:
            direction = 'decreasing'
        else:
            direction = 'stable'

        return {
            'direction': direction,
            'change_percent': round(change_percent, 2),
            'previous_value': float(previous.value),
            'previous_date': previous.calculated_at.isoformat(),
        }

    def _get_minimum_fields(self) -> List[str]:
        """
        Get minimum fields for metrics responses.

        Returns:
            List of field names
        """
        return [
            'metric_name', 'display_name', 'value', 'dimensions', 'calculated_at'
        ]

    def _get_record_type(self) -> str:
        """
        Get record type for metrics.

        Returns:
            Record type string
        """
        return 'metrics'
