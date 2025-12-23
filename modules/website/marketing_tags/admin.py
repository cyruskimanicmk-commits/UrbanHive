"""
Admin interface for Marketing Tag Configurations.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.contrib.admin import SimpleListFilter
from django.db.models import Q
from .models import MarketingTagConfig


class EnvironmentFilter(SimpleListFilter):
    """Filter by environment."""
    title = "environment"
    parameter_name = "environment"
    
    def lookups(self, request, model_admin):
        return MarketingTagConfig.ENVIRONMENT_CHOICES
    
    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(environment=self.value())
        return queryset


class TagTypeFilter(SimpleListFilter):
    """Filter by tag type."""
    title = "tag type"
    parameter_name = "tag_type"
    
    def lookups(self, request, model_admin):
        return MarketingTagConfig.TAG_TYPE_CHOICES
    
    def queryset(self, request, queryset):
        if self.value():
            return queryset.filter(tag_type=self.value())
        return queryset


class ActiveStatusFilter(SimpleListFilter):
    """Filter by active status."""
    title = "status"
    parameter_name = "is_active"
    
    def lookups(self, request, model_admin):
        return [
            ("true", "Active"),
            ("false", "Inactive"),
        ]
    
    def queryset(self, request, queryset):
        if self.value() == "true":
            return queryset.filter(is_active=True)
        elif self.value() == "false":
            return queryset.filter(is_active=False)
        return queryset


@admin.register(MarketingTagConfig)
class MarketingTagConfigAdmin(admin.ModelAdmin):
    """Admin configuration for Marketing Tag Configurations."""
    
    list_display = (
        "name_display",
        "tag_type_display",
        "environment_display",
        "tag_id_display",
        "priority",
        "is_active_display",
        "created_at",
        "updated_at",
    )
    
    list_filter = (
        EnvironmentFilter,
        TagTypeFilter,
        ActiveStatusFilter,
        "priority",
        "created_at",
    )
    
    search_fields = (
        "name",
        "container_id",
        "pixel_id",
        "tracking_id",
        "measurement_id",
        "api_key",
        "notes",
    )
    
    readonly_fields = (
        "created_at",
        "updated_at",
        "created_by_display",
        "updated_by_display",
        "validation_status",
        "custom_config_display",
        "script_code_display",
    )
    
    fieldsets = (
        ("Basic Information", {
            "fields": (
                "name",
                "tag_type",
                "environment",
                "is_active",
                "priority",
            )
        }),
        ("Tag Configuration", {
            "fields": (
                "container_id",
                "pixel_id",
                "tracking_id",
                "api_key",
                "measurement_id",
            ),
            "description": "Configure the appropriate fields based on tag type. "
                          "GTM uses container_id, Facebook/LinkedIn use pixel_id, "
                          "Google Analytics/Ads use tracking_id/measurement_id, etc.",
        }),
        ("Custom Configuration", {
            "fields": (
                "custom_config_display",
                "script_url",
                "script_code_display",
            ),
            "classes": ("collapse",),
            "description": "For custom tags or additional configuration.",
        }),
        ("Additional Information", {
            "fields": (
                "notes",
            ),
            "classes": ("collapse",),
        }),
        ("Metadata", {
            "fields": (
                "created_at",
                "updated_at",
                "created_by",
                "updated_by",
                "created_by_display",
                "updated_by_display",
                "validation_status",
            ),
            "classes": ("collapse",),
        }),
    )
    
    autocomplete_fields = ["created_by", "updated_by"]
    
    ordering = ["environment", "-priority", "tag_type", "name"]
    list_per_page = 50
    
    def get_queryset(self, request):
        """Optimize queryset."""
        return super().get_queryset(request).select_related("created_by", "updated_by")
    
    def name_display(self, obj):
        """Display name with link."""
        return format_html(
            '<a href="{}">{}</a>',
            reverse("admin:marketing_tags_marketingtagconfig_change", args=[obj.pk]),
            obj.name
        )
    name_display.short_description = "Name"
    name_display.admin_order_field = "name"
    
    def tag_type_display(self, obj):
        """Display tag type with color coding."""
        colors = {
            "gtm": "#4CAF50",  # Green
            "facebook_pixel": "#1877F2",  # Facebook Blue
            "google_ads": "#4285F4",  # Google Blue
            "google_analytics": "#F4B400",  # Google Yellow
            "linkedin_insight": "#0077B5",  # LinkedIn Blue
            "twitter_pixel": "#1DA1F2",  # Twitter Blue
            "tiktok_pixel": "#000000",  # TikTok Black
            "pinterest_pixel": "#BD081C",  # Pinterest Red
            "segment": "#4F46E5",  # Segment Purple
            "hotjar": "#FD3A69",  # Hotjar Pink
            "mixpanel": "#6F42C1",  # Mixpanel Purple
            "amplitude": "#5F5CE7",  # Amplitude Purple
            "custom": "#757575",  # Gray
        }
        color = colors.get(obj.tag_type, "#757575")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_tag_type_display()
        )
    tag_type_display.short_description = "Tag Type"
    tag_type_display.admin_order_field = "tag_type"
    
    def environment_display(self, obj):
        """Display environment with color coding."""
        colors = {
            "development": "#2196F3",  # Blue
            "staging": "#FF9800",  # Orange
            "production": "#4CAF50",  # Green
        }
        color = colors.get(obj.environment, "#757575")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_environment_display()
        )
    environment_display.short_description = "Environment"
    environment_display.admin_order_field = "environment"
    
    def tag_id_display(self, obj):
        """Display the tag ID with tooltip."""
        tag_id = obj.display_id
        if tag_id and tag_id != "Not configured":
            if len(tag_id) > 20:
                return format_html(
                    '<span title="{}">{}...</span>',
                    tag_id,
                    tag_id[:17]
                )
            return tag_id
        return format_html('<span style="color: #999;">Not configured</span>')
    tag_id_display.short_description = "Tag ID"
    
    def is_active_display(self, obj):
        """Display active status with icon."""
        if obj.is_active:
            return format_html(
                '<span style="color: #4CAF50; font-weight: bold;">✓ Active</span>'
            )
        return format_html(
            '<span style="color: #999;">✗ Inactive</span>'
        )
    is_active_display.short_description = "Status"
    is_active_display.admin_order_field = "is_active"
    
    def created_by_display(self, obj):
        """Display created by with link."""
        if obj.created_by:
            return format_html(
                '<a href="/admin/accounts/customuser/{}/change/">{}</a>',
                obj.created_by.id,
                obj.created_by.email
            )
        return format_html('<span style="color: #999;">—</span>')
    created_by_display.short_description = "Created By"
    
    def updated_by_display(self, obj):
        """Display updated by with link."""
        if obj.updated_by:
            return format_html(
                '<a href="/admin/accounts/customuser/{}/change/">{}</a>',
                obj.updated_by.id,
                obj.updated_by.email
            )
        return format_html('<span style="color: #999;">—</span>')
    updated_by_display.short_description = "Updated By"
    
    def validation_status(self, obj):
        """Display validation status."""
        is_valid = obj.is_valid()
        if is_valid:
            return format_html(
                '<span style="color: #4CAF50; font-weight: bold;">✓ Valid</span>'
            )
        return format_html(
            '<span style="color: #F44336; font-weight: bold;">✗ Invalid</span>'
        )
    validation_status.short_description = "Validation"
    
    def custom_config_display(self, obj):
        """Display custom config as formatted JSON."""
        if obj.custom_config:
            import json
            return format_html(
                '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; '
                'max-height: 200px; overflow: auto;">{}</pre>',
                json.dumps(obj.custom_config, indent=2)
            )
        return format_html('<span style="color: #999;">No custom configuration</span>')
    custom_config_display.short_description = "Custom Config"
    
    def script_code_display(self, obj):
        """Display script code."""
        if obj.script_code:
            return format_html(
                '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; '
                'max-height: 200px; overflow: auto;">{}</pre>',
                obj.script_code
            )
        return format_html('<span style="color: #999;">No script code</span>')
    script_code_display.short_description = "Script Code"
    
    def save_model(self, request, obj, form, change):
        """Save model with user tracking."""
        if not change:
            # New object
            obj.created_by = request.user
        obj.updated_by = request.user
        super().save_model(request, obj, form, change)
    
    actions = ["activate_tags", "deactivate_tags"]
    
    def activate_tags(self, request, queryset):
        """Activate selected tags."""
        count = queryset.update(is_active=True)
        self.message_user(request, f"{count} tag configuration(s) activated.")
    activate_tags.short_description = "Activate selected tag configurations"
    
    def deactivate_tags(self, request, queryset):
        """Deactivate selected tags."""
        count = queryset.update(is_active=False)
        self.message_user(request, f"{count} tag configuration(s) deactivated.")
    deactivate_tags.short_description = "Deactivate selected tag configurations"

