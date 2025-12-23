from django.db import models
from django.contrib.postgres.fields import JSONField
from django.core.validators import MinValueValidator, MaxValueValidator
import uuid


class MetricsCatalog(models.Model):
    """
    Canonical catalog of KPIs with formulas, dimensions, and ownership.
    Defines what metrics are available and how they should be calculated.
    """

    METRIC_TYPES = [
        ('count', 'Count'),
        ('sum', 'Sum'),
        ('average', 'Average'),
        ('percentage', 'Percentage'),
        ('ratio', 'Ratio'),
        ('trend', 'Trend'),
    ]

    FREQUENCY_TYPES = [
        ('real_time', 'Real-time'),
        ('hourly', 'Hourly'),
        ('daily', 'Daily'),
        ('weekly', 'Weekly'),
        ('monthly', 'Monthly'),
        ('quarterly', 'Quarterly'),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)

    # Metric definition
    name = models.CharField(max_length=100, unique=True)  # e.g., 'lead_to_visit_rate'
    display_name = models.CharField(max_length=200)  # e.g., 'Lead to Visit Conversion Rate'
    description = models.TextField()

    # Calculation details
    metric_type = models.CharField(max_length=20, choices=METRIC_TYPES)
    formula = models.TextField()  # SQL expression or calculation logic
    numerator_field = models.CharField(max_length=100, blank=True)  # For ratios
    denominator_field = models.CharField(max_length=100, blank=True)  # For ratios

    # Dimensions and filters
    dimensions = JSONField(default=list)  # ['county', 'locality', 'project', 'time_period']
    required_filters = JSONField(default=dict)  # {'project_id': 'required', 'county': 'optional'}

    # Data freshness and performance
    update_frequency = models.CharField(max_length=20, choices=FREQUENCY_TYPES, default='daily')
    expected_freshness_hours = models.PositiveIntegerField(default=24)
    cache_ttl_seconds = models.PositiveIntegerField(default=3600)

    # Ownership and governance
    owner_team = models.CharField(max_length=100)  # e.g., 'marketing', 'sales', 'finance'
    owner_contact = models.EmailField()
    data_steward = models.CharField(max_length=100)

    # Security and access
    requires_admin_approval = models.BooleanField(default=False)
    allowed_roles = JSONField(default=list)  # List of roles that can access this metric
    restricted_dimensions = JSONField(default=list)  # Dimensions that leak sensitive data

    # Metadata
    tags = JSONField(default=list)  # ['conversion', 'lead', 'kenya', 'machakos']
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['name']
        indexes = [
            models.Index(fields=['name']),
            models.Index(fields=['owner_team']),
            models.Index(fields=['is_active', 'name']),
        ]

    def __str__(self):
        return f"{self.name}: {self.display_name}"

    def get_formula_context(self):
        """Return context needed to execute the formula"""
        return {
            'formula': self.formula,
            'numerator': self.numerator_field,
            'denominator': self.denominator_field,
            'dimensions': self.dimensions,
        }


class MetricsSnapshot(models.Model):
    """
    Pre-calculated metric values stored for performance and auditability.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    metric = models.ForeignKey(MetricsCatalog, on_delete=models.CASCADE, related_name='snapshots')

    # Dimension values
    dimension_values = JSONField(default=dict)  # {'county': 'Machakos', 'project_id': 'uuid'}

    # Calculated value
    value = models.DecimalField(max_digits=20, decimal_places=6)
    value_type = models.CharField(max_length=20, default='number')  # 'number', 'percentage', 'currency'

    # Calculation metadata
    calculated_at = models.DateTimeField()
    calculation_duration_ms = models.PositiveIntegerField(null=True)
    data_points_count = models.PositiveIntegerField(default=0)

    # Confidence and quality
    confidence_level = models.DecimalField(
        max_digits=3, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        null=True
    )
    quality_score = models.DecimalField(
        max_digits=3, decimal_places=2,
        validators=[MinValueValidator(0), MaxValueValidator(1)],
        null=True
    )

    # Audit trail
    calculated_by_user = models.CharField(max_length=100, blank=True)  # User or system
    source_query = models.TextField(blank=True)  # SQL query used
    source_tables = JSONField(default=list)  # Tables accessed

    # Freshness tracking
    expires_at = models.DateTimeField()
    is_stale = models.BooleanField(default=False)

    class Meta:
        ordering = ['-calculated_at']
        indexes = [
            models.Index(fields=['metric', '-calculated_at']),
            models.Index(fields=['calculated_at']),
            models.Index(fields=['expires_at']),
            models.Index(fields=['dimension_values']),  # JSON index for common queries
        ]
        unique_together = [['metric', 'dimension_values', 'calculated_at']]

    def __str__(self):
        dims = ', '.join(f"{k}={v}" for k, v in self.dimension_values.items())
        return f"{self.metric.name}={self.value} ({dims}) at {self.calculated_at}"

    @property
    def is_fresh(self):
        """Check if snapshot is still fresh"""
        from django.utils import timezone
        return timezone.now() < self.expires_at and not self.is_stale


class MetricsDefinition(models.Model):
    """
    Predefined metric definitions for common KPIs.
    """

    name = models.CharField(max_length=100, primary_key=True)
    display_name = models.CharField(max_length=200)
    description = models.TextField()
    formula = models.TextField()
    dimensions = JSONField(default=list)
    owner_team = models.CharField(max_length=100)

    @classmethod
    def get_definitions(cls):
        """Return all predefined metric definitions"""
        return {
            'lead_to_visit_rate': {
                'display_name': 'Lead to Visit Conversion Rate',
                'description': 'Percentage of leads that result in property visits',
                'formula': 'COUNT(visits) / COUNT(leads) * 100',
                'dimensions': ['county', 'locality', 'project', 'time_period'],
                'owner_team': 'sales',
            },
            'visit_to_reservation_rate': {
                'display_name': 'Visit to Reservation Conversion Rate',
                'description': 'Percentage of visits that result in reservations',
                'formula': 'COUNT(reservations) / COUNT(visits) * 100',
                'dimensions': ['county', 'locality', 'project', 'time_period'],
                'owner_team': 'sales',
            },
            'cleared_deposit_conversion': {
                'display_name': 'Cleared Deposit Conversion Rate',
                'description': 'Percentage of reservations with cleared deposits',
                'formula': 'COUNT(cleared_deposits) / COUNT(reservations) * 100',
                'dimensions': ['county', 'locality', 'project', 'time_period'],
                'owner_team': 'finance',
            },
            'overdue_installment_volume': {
                'display_name': 'Overdue Installment Volume',
                'description': 'Total value of overdue installment payments',
                'formula': 'SUM(overdue_amount)',
                'dimensions': ['county', 'locality', 'project', 'age_bucket'],
                'owner_team': 'finance',
            },
            'reconciliation_breaks': {
                'display_name': 'Reconciliation Breaks',
                'description': 'Count of unreconciled transactions',
                'formula': 'COUNT(unreconciled_transactions)',
                'dimensions': ['county', 'locality', 'project', 'break_type'],
                'owner_team': 'finance',
            },
            'approval_bottlenecks': {
                'display_name': 'Approval Bottlenecks',
                'description': 'Average time for approval workflows',
                'formula': 'AVG(approval_duration_hours)',
                'dimensions': ['workflow_type', 'approver_role', 'county'],
                'owner_team': 'operations',
            },
            'demand_ranking_drivers': {
                'display_name': 'Demand Ranking Drivers',
                'description': 'Factors influencing property demand ranking',
                'formula': 'CORRELATION(demand_score, [price, location, amenities])',
                'dimensions': ['county', 'locality', 'property_type'],
                'owner_team': 'analytics',
            },
        }
