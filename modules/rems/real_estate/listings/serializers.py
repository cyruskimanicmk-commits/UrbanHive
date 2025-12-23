from rest_framework import serializers
from rest_framework.exceptions import ValidationError
from django.contrib.auth import get_user_model
from .models import (
    Category,
    SubCategory,
    Location,
    Listing,
    ListingMedia,
    PaymentPlan,
    ListingPaymentPlan,
    DemandScore,
    InventoryItem,
)

User = get_user_model()

class UserSerializer(serializers.ModelSerializer):
    class Meta:
        model = User
        fields = ('id', 'username', 'email', 'first_name', 'last_name')
        read_only_fields = ('id',)

class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ('id', 'name', 'parent', 'gps_coordinates', 'level')
        read_only_fields = ('id',)

class InventoryItemSerializer(serializers.ModelSerializer):
    location = LocationSerializer(read_only=True)
    location_id = serializers.PrimaryKeyRelatedField(
        queryset=Location.objects.all(),
        source='location',
        write_only=True,
        required=True
    )
    
    class Meta:
        model = InventoryItem
        fields = (
            'id',
            'title_reference',
            'location',
            'location_id',
            'size_sqm',
            'tenure_type',
            'metadata',
            'created_at',
            'updated_at',
        )
        read_only_fields = ('id', 'created_at', 'updated_at')

class CategorySerializer(serializers.ModelSerializer):
    class Meta:
        model = Category
        fields = ('id', 'name', 'description', 'icon')
        read_only_fields = ('id',)

class SubCategorySerializer(serializers.ModelSerializer):
    category = serializers.SlugRelatedField(slug_field='name', queryset=Category.objects.all())
    
    class Meta:
        model = SubCategory
        fields = ('id', 'name', 'description', 'category')
        read_only_fields = ('id',)

class ListingMediaSerializer(serializers.ModelSerializer):
    class Meta:
        model = ListingMedia
        fields = ('id', 'file', 'media_type', 'caption', 'is_primary', 'created_at')
        read_only_fields = ('id', 'created_at')

class PaymentPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentPlan
        fields = ('id', 'name', 'description', 'is_active', 'terms', 'created_at', 'updated_at')
        read_only_fields = ('id', 'created_at', 'updated_at')

class ListingPaymentPlanSerializer(serializers.ModelSerializer):
    payment_plan = PaymentPlanSerializer()
    
    class Meta:
        model = ListingPaymentPlan
        fields = ('id', 'payment_plan', 'is_active', 'terms_override', 'created_at')
        read_only_fields = ('id', 'created_at')

class ListingSerializer(serializers.ModelSerializer):
    created_by = UserSerializer(read_only=True)
    media_files = ListingMediaSerializer(many=True, read_only=True)
    payment_plans = ListingPaymentPlanSerializer(source='listingpaymentplan_set', many=True, read_only=True)
    demand_score = serializers.FloatField(source='demand_score.score', read_only=True)
    
    class Meta:
        model = Listing
        fields = (
            'id',
            'public_id',
            'plot',
            'category',
            'tenure',
            'zoning',
            'serviced',
            'topography',
            'access',
            'risk_profile',
            'status',
            'price',
            'pricing_version',
            'media',
            'due_diligence_flags',
            'readiness_evidence',
            'readiness_checked_at',
            'created_by',
            'created_at',
            'updated_at',
            'media_files',
            'payment_plans',
            'demand_score',
        )
        read_only_fields = ('id', 'public_id', 'created_at', 'updated_at')
    
    def validate(self, data):
        # Ensure price is positive
        if 'price' in data and data['price'] <= 0:
            raise ValidationError({"price": "Price must be greater than zero."})
            
        return data

class ListingCreateUpdateSerializer(serializers.ModelSerializer):
    class Meta:
        model = Listing
        fields = (
            'plot',
            'category',
            'tenure',
            'zoning',
            'serviced',
            'topography',
            'access',
            'risk_profile',
            'status',
            'price',
            'pricing_version',
            'media',
            'due_diligence_flags',
            'readiness_evidence',
        )
    
    def validate(self, data):
        user = self.context['request'].user

        # Only allow status changes beyond draft by staff/admin
        if data.get('status') and data['status'] not in [Listing.Status.DRAFT, Listing.Status.READY_REVIEW]:
            if not user.is_staff:
                raise ValidationError({"status": "Only staff may set non-draft statuses."})
        
        return data

class DemandScoreSerializer(serializers.ModelSerializer):
    class Meta:
        model = DemandScore
        fields = ('score', 'last_updated', 'metrics')
        read_only_fields = fields

class ListingSearchSerializer(serializers.Serializer):
    query = serializers.CharField(required=False, allow_blank=True)
    category = serializers.CharField(required=False)
    subcategory = serializers.CharField(required=False)
    location = serializers.IntegerField(required=False, min_value=1)
    min_price = serializers.DecimalField(required=False, max_digits=15, decimal_places=2, min_value=0)
    max_price = serializers.DecimalField(required=False, max_digits=15, decimal_places=2, min_value=0)
    min_size = serializers.DecimalField(required=False, max_digits=12, decimal_places=2, min_value=0)
    max_size = serializers.DecimalField(required=False, max_digits=12, decimal_places=2, min_value=0)
    tenure_type = serializers.CharField(required=False)
    is_featured = serializers.BooleanField(required=False)
    is_verified = serializers.BooleanField(required=False)
    
    def validate(self, data):
        # Ensure min_price is less than max_price if both are provided
        if 'min_price' in data and 'max_price' in data:
            if data['min_price'] > data['max_price']:
                raise ValidationError({"min_price": "Minimum price cannot be greater than maximum price."})
        
        # Ensure min_size is less than max_size if both are provided
        if 'min_size' in data and 'max_size' in data:
            if data['min_size'] > data['max_size']:
                raise ValidationError({"min_size": "Minimum size cannot be greater than maximum size."})
                
        return data
