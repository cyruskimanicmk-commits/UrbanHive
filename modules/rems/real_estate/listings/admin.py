from django.contrib import admin
from django.utils.html import format_html
from django.utils.translation import gettext_lazy as _
from .models import (
    Category, SubCategory, Location, InventoryItem, Listing, 
    ListingMedia, ListingPriceHistory, ListingStatusHistory,
    PaymentPlan, ListingPaymentPlan, DemandScore
)

@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'description', 'icon')
    search_fields = ('name', 'description')
    prepopulated_fields = {}

@admin.register(SubCategory)
class SubCategoryAdmin(admin.ModelAdmin):
    list_display = ('name', 'category', 'description')
    list_filter = ('category',)
    search_fields = ('name', 'description')
    list_select_related = ('category',)

@admin.register(Location)
class LocationAdmin(admin.ModelAdmin):
    list_display = ('name', 'parent', 'level', 'gps_coordinates')
    list_filter = ('level',)
    search_fields = ('name', 'gps_coordinates')
    list_select_related = ('parent',)

class ListingMediaInline(admin.TabularInline):
    model = ListingMedia
    extra = 1
    fields = ('file', 'media_type', 'is_primary', 'caption')

class ListingPaymentPlanInline(admin.TabularInline):
    model = ListingPaymentPlan
    extra = 1
    raw_id_fields = ('payment_plan',)

@admin.register(InventoryItem)
class InventoryItemAdmin(admin.ModelAdmin):
    list_display = ('title_reference', 'location', 'tenure_type', 'size_sqm', 'created_at')
    list_filter = ('tenure_type', 'created_at')
    search_fields = ('title_reference', 'metadata')
    list_select_related = ('location',)
    readonly_fields = ('created_at', 'updated_at')
    date_hierarchy = 'created_at'

@admin.register(Listing)
class ListingAdmin(admin.ModelAdmin):
    list_display = ('inventory', 'category', 'status', 'price', 'is_featured', 'is_verified', 'created_at')
    list_filter = ('status', 'category', 'is_featured', 'is_verified', 'created_at')
    search_fields = ('inventory__title_reference', 'description')
    list_select_related = ('inventory', 'category', 'subcategory', 'created_by')
    readonly_fields = ('created_at', 'updated_at', 'published_at', 'version')
    date_hierarchy = 'created_at'
    inlines = [ListingMediaInline, ListingPaymentPlanInline]
    
    fieldsets = (
        (None, {
            'fields': ('inventory', 'category', 'subcategory', 'status')
        }),
        ('Pricing', {
            'fields': ('price', 'is_featured')
        }),
        ('Content', {
            'fields': ('description', 'features')
        }),
        ('Verification', {
            'fields': ('is_verified', 'legal_approved', 'finance_approved')
        }),
        ('Metadata', {
            'fields': ('created_by', 'created_at', 'updated_at', 'published_at', 'version', 'previous_version')
        }),
    )
    
    def save_model(self, request, obj, form, change):
        if not obj.pk:
            obj.created_by = request.user
        super().save_model(request, obj, form, change)

@admin.register(ListingMedia)
class ListingMediaAdmin(admin.ModelAdmin):
    list_display = ('listing', 'media_type', 'is_primary', 'created_at')
    list_filter = ('media_type', 'is_primary')
    search_fields = ('listing__inventory__title_reference', 'caption')
    list_select_related = ('listing',)
    readonly_fields = ('created_at',)
    date_hierarchy = 'created_at'

@admin.register(PaymentPlan)
class PaymentPlanAdmin(admin.ModelAdmin):
    list_display = ('name', 'is_active', 'created_at')
    list_filter = ('is_active', 'created_at')
    search_fields = ('name', 'description')
    readonly_fields = ('created_at', 'updated_at')

@admin.register(ListingPriceHistory)
class ListingPriceHistoryAdmin(admin.ModelAdmin):
    list_display = ('listing', 'old_price', 'new_price', 'changed_by', 'changed_at')
    list_select_related = ('listing', 'changed_by')
    readonly_fields = ('listing', 'old_price', 'new_price', 'changed_by', 'changed_at', 'reason')
    date_hierarchy = 'changed_at'
    
    def has_add_permission(self, request):
        return False

@admin.register(ListingStatusHistory)
class ListingStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ('listing', 'old_status', 'new_status', 'changed_by', 'changed_at')
    list_filter = ('old_status', 'new_status')
    list_select_related = ('listing', 'changed_by')
    readonly_fields = ('listing', 'old_status', 'new_status', 'changed_by', 'changed_at', 'notes')
    date_hierarchy = 'changed_at'
    
    def has_add_permission(self, request):
        return False

@admin.register(DemandScore)
class DemandScoreAdmin(admin.ModelAdmin):
    list_display = ('listing', 'score', 'last_updated')
    list_select_related = ('listing',)
    readonly_fields = ('listing', 'last_updated')
    date_hierarchy = 'last_updated'
