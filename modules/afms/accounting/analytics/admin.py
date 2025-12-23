from django.contrib import admin
from django.utils.html import format_html
from django.utils import timezone
from django.contrib.admin import DateFieldListFilter
from django.db.models import Q
from datetime import datetime, timedelta
from .models import Event, DailyKPI
from .admin_filters import DateRangeFilter


@admin.register(Event)
class EventAdmin(admin.ModelAdmin):
    """Admin configuration for Event model."""
    
    list_display = (
        "event_name_display",
        "event_type",
        "user_display",
        "session_id_short",
        "path",
        "timestamp",
        "properties_preview",
    )
    list_filter = (
        DateRangeFilter,  # Custom date range filter
        "event_type",
        ("user", admin.RelatedOnlyFieldListFilter),
        ("timestamp", DateFieldListFilter),
        "device_type",
        "browser",
        "os",
    )
    search_fields = (
        "event_name",
        "session_id",
        "user__email",
        "user__first_name",
        "user__last_name",
        "path",
        "url",
        "ip_address",
    )
    readonly_fields = (
        "session_id",
        "event_name",
        "event_type",
        "user",
        "timestamp",
        "url",
        "path",
        "referrer",
        "user_agent",
        "ip_address",
        "device_type",
        "browser",
        "os",
        "event_properties_display",
    )
    fieldsets = (
        ("Event Information", {
            "fields": ("event_name", "event_type", "session_id", "timestamp")
        }),
        ("User Information", {
            "fields": ("user",)
        }),
        ("Location Information", {
            "fields": ("url", "path", "referrer")
        }),
        ("Device & Browser", {
            "fields": ("user_agent", "ip_address", "device_type", "browser", "os"),
            "classes": ("collapse",)
        }),
        ("Event Properties", {
            "fields": ("event_properties_display",),
            "classes": ("collapse",)
        }),
    )
    date_hierarchy = "timestamp"
    ordering = ["-timestamp"]
    list_per_page = 100
    
    
    def event_name_display(self, obj):
        """Display event name with badge."""
        color_map = {
            "page_view": "#4CAF50",
            "click": "#2196F3",
            "conversion": "#FF9800",
            "form_submit": "#9C27B0",
            "download": "#00BCD4",
            "custom": "#757575",
        }
        color = color_map.get(obj.event_type, "#757575")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; border-radius: 3px; font-weight: bold;">{}</span>',
            color,
            obj.event_name
        )
    event_name_display.short_description = "Event"
    event_name_display.admin_order_field = "event_name"
    
    def user_display(self, obj):
        """Display user email with link."""
        if obj.user:
            return format_html(
                '<a href="/admin/accounts/customuser/{}/change/">{}</a>',
                obj.user.id,
                obj.user.email
            )
        return format_html('<span style="color: #999;">Anonymous</span>')
    user_display.short_description = "User"
    user_display.admin_order_field = "user__email"
    
    def session_id_short(self, obj):
        """Display shortened session ID."""
        if len(obj.session_id) > 20:
            return format_html(
                '<span title="{}">{}</span>',
                obj.session_id,
                obj.session_id[:20] + "..."
            )
        return obj.session_id
    session_id_short.short_description = "Session ID"
    session_id_short.admin_order_field = "session_id"
    
    def properties_preview(self, obj):
        """Display preview of event properties."""
        if obj.event_properties:
            import json
            props_str = json.dumps(obj.event_properties, indent=2)
            if len(props_str) > 100:
                props_str = props_str[:100] + "..."
            return format_html(
                '<pre style="background: #f5f5f5; padding: 5px; border-radius: 3px; font-size: 11px; max-width: 300px; overflow: hidden; text-overflow: ellipsis;">{}</pre>',
                props_str
            )
        return "-"
    properties_preview.short_description = "Properties"
    
    def event_properties_display(self, obj):
        """Display event properties in a readable format."""
        if obj.event_properties:
            import json
            return format_html(
                '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 400px; overflow: auto;">{}</pre>',
                json.dumps(obj.event_properties, indent=2)
            )
        return "No properties"
    event_properties_display.short_description = "Event Properties"
    
    def get_queryset(self, request):
        """Optimize queryset by selecting related user."""
        return super().get_queryset(request).select_related("user")
    
    def has_add_permission(self, request):
        """Disable adding events from admin (should be done via API/views)."""
        return False
    
    actions = ["export_selected"]
    
    def export_selected(self, request, queryset):
        """Export selected events to CSV (placeholder)."""
        self.message_user(request, f"Exporting {queryset.count()} events... (Feature to be implemented)")
    export_selected.short_description = "Export selected events"


@admin.register(DailyKPI)
class DailyKPIAdmin(admin.ModelAdmin):
    """Admin configuration for DailyKPI model."""
    
    list_display = (
        "date",
        "total_leads",
        "new_leads",
        "conversions",
        "conversion_rate_display",
        "granted_consents",
        "consent_rate_display",
        "active_users",
        "updated_at",
    )
    list_filter = (
        "date",
        "updated_at",
    )
    search_fields = ("date",)
    readonly_fields = (
        "date",
        "total_leads",
        "new_leads",
        "conversions",
        "conversion_rate",
        "total_consents",
        "granted_consents",
        "consent_rate",
        "active_users",
        "created_at",
        "updated_at",
    )
    fieldsets = (
        ("Date", {
            "fields": ("date",)
        }),
        ("Lead Metrics", {
            "fields": ("total_leads", "new_leads", "conversions", "conversion_rate")
        }),
        ("Consent Metrics", {
            "fields": ("total_consents", "granted_consents", "consent_rate", "active_users")
        }),
        ("Metadata", {
            "fields": ("created_at", "updated_at"),
            "classes": ("collapse",)
        }),
    )
    date_hierarchy = "date"
    ordering = ["-date"]
    
    def conversion_rate_display(self, obj):
        """Display conversion rate with color coding."""
        rate = float(obj.conversion_rate)
        if rate >= 10:
            color = "#4CAF50"  # Green
        elif rate >= 5:
            color = "#FF9800"  # Orange
        else:
            color = "#F44336"  # Red
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{:.2f}%</span>',
            color,
            rate
        )
    conversion_rate_display.short_description = "Conversion Rate"
    conversion_rate_display.admin_order_field = "conversion_rate"
    
    def consent_rate_display(self, obj):
        """Display consent rate with color coding."""
        rate = float(obj.consent_rate)
        if rate >= 80:
            color = "#4CAF50"  # Green
        elif rate >= 50:
            color = "#FF9800"  # Orange
        else:
            color = "#F44336"  # Red
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{:.2f}%</span>',
            color,
            rate
        )
    consent_rate_display.short_description = "Consent Rate"
    consent_rate_display.admin_order_field = "consent_rate"
    
    def has_add_permission(self, request):
        """Disable manual creation - use management command instead."""
        return False
    
    def has_delete_permission(self, request, obj=None):
        """Allow deletion of KPI records."""
        return True
