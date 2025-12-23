"""
Admin interface for A/B Testing models.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils import timezone
from .models import ABTest, UserVariantAssignment
from .utils import get_test_statistics


@admin.register(ABTest)
class ABTestAdmin(admin.ModelAdmin):
    """Admin configuration for ABTest model."""
    
    list_display = (
        "name",
        "status_display",
        "variant_a_name",
        "variant_b_name",
        "traffic_split_display",
        "conversion_goal",
        "is_active_display",
        "assignments_count",
        "conversions_count",
        "created_at",
    )
    
    list_filter = (
        "status",
        "created_at",
        "start_date",
        "end_date",
    )
    
    search_fields = (
        "name",
        "description",
        "conversion_goal",
    )
    
    readonly_fields = (
        "created_at",
        "updated_at",
        "created_by_display",
        "statistics_display",
        "is_active_display",
    )
    
    fieldsets = (
        ("Basic Information", {
            "fields": (
                "name",
                "description",
                "status",
            )
        }),
        ("Variant Configuration", {
            "fields": (
                "variant_a_name",
                "variant_b_name",
                "traffic_split",
                "traffic_split_display",
            )
        }),
        ("Conversion Goal", {
            "fields": (
                "conversion_goal",
            )
        }),
        ("Test Period", {
            "fields": (
                "start_date",
                "end_date",
            )
        }),
        ("Statistics", {
            "fields": (
                "statistics_display",
                "is_active_display",
            ),
            "classes": ("collapse",),
        }),
        ("Metadata", {
            "fields": (
                "created_at",
                "updated_at",
                "created_by",
                "created_by_display",
            ),
            "classes": ("collapse",),
        }),
    )
    
    autocomplete_fields = ["created_by"]
    
    ordering = ["-created_at"]
    
    def status_display(self, obj):
        """Display status with color coding."""
        colors = {
            "draft": "#999",
            "active": "#4CAF50",
            "paused": "#FF9800",
            "completed": "#2196F3",
        }
        color = colors.get(obj.status, "#999")
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-weight: bold; font-size: 11px;">{}</span>',
            color,
            obj.get_status_display()
        )
    status_display.short_description = "Status"
    status_display.admin_order_field = "status"
    
    def traffic_split_display(self, obj):
        """Display traffic split visually."""
        return format_html(
            '<div style="display: flex; align-items: center; gap: 10px;">'
            '<span>{}</span>'
            '<div style="flex: 1; height: 20px; background: #f0f0f0; border-radius: 10px; overflow: hidden; display: flex;">'
            '<div style="width: {}%; background: #4CAF50;"></div>'
            '<div style="width: {}%; background: #2196F3;"></div>'
            '</div>'
            '<span>{}</span>'
            '</div>',
            obj.variant_a_name,
            obj.variant_a_percentage,
            obj.traffic_split,
            obj.variant_b_name,
        )
    traffic_split_display.short_description = "Traffic Split"
    
    def is_active_display(self, obj):
        """Display active status."""
        if obj.is_active:
            return format_html(
                '<span style="color: #4CAF50; font-weight: bold;">✓ Active</span>'
            )
        return format_html(
            '<span style="color: #999;">✗ Inactive</span>'
        )
    is_active_display.short_description = "Is Active"
    
    def assignments_count(self, obj):
        """Display total assignment count."""
        count = obj.assignments.count()
        return format_html(
            '<a href="/admin/ab_testing/uservariantassignment/?test__id__exact={}">{}</a>',
            obj.id,
            count
        )
    assignments_count.short_description = "Assignments"
    
    def conversions_count(self, obj):
        """Display total conversion count."""
        count = obj.assignments.filter(conversion_count__gt=0).count()
        return count
    conversions_count.short_description = "Conversions"
    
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
    
    def statistics_display(self, obj):
        """Display test statistics."""
        stats = get_test_statistics(obj.name)
        
        if not stats:
            return format_html('<span style="color: #999;">No statistics available</span>')
        
        variant_a = stats["variant_a"]
        variant_b = stats["variant_b"]
        
        return format_html(
            '<div style="padding: 10px; background: #f5f5f5; border-radius: 4px;">'
            '<h4>Test Statistics</h4>'
            '<table style="width: 100%; margin-top: 10px;">'
            '<tr>'
            '<th>Variant</th>'
            '<th>Assignments</th>'
            '<th>Conversions</th>'
            '<th>Conversion Rate</th>'
            '</tr>'
            '<tr>'
            '<td><strong>{}</strong></td>'
            '<td>{}</td>'
            '<td>{}</td>'
            '<td><strong>{}%</strong></td>'
            '</tr>'
            '<tr>'
            '<td><strong>{}</strong></td>'
            '<td>{}</td>'
            '<td>{}</td>'
            '<td><strong>{}%</strong></td>'
            '</tr>'
            '</table>'
            '<div style="margin-top: 10px; padding: 10px; background: {}; color: white; border-radius: 4px;">'
            '<strong>Improvement: {}%</strong>'
            '</div>'
            '</div>',
            variant_a["name"],
            variant_a["assignments"],
            variant_a["conversions"],
            variant_a["conversion_rate"],
            variant_b["name"],
            variant_b["assignments"],
            variant_b["conversions"],
            variant_b["conversion_rate"],
            "#4CAF50" if stats["improvement"] > 0 else "#F44336",
            stats["improvement"],
        )
    statistics_display.short_description = "Statistics"


@admin.register(UserVariantAssignment)
class UserVariantAssignmentAdmin(admin.ModelAdmin):
    """Admin configuration for UserVariantAssignment model."""
    
    list_display = (
        "test",
        "user_display",
        "session_id_display",
        "variant_display",
        "conversion_count",
        "last_conversion_at",
        "assigned_at",
    )
    
    list_filter = (
        "test",
        "variant",
        "assigned_at",
        "conversion_count",
    )
    
    search_fields = (
        "test__name",
        "user__email",
        "session_id",
    )
    
    readonly_fields = (
        "assigned_at",
        "last_conversion_at",
    )
    
    fieldsets = (
        ("Assignment", {
            "fields": (
                "test",
                "user",
                "session_id",
                "variant",
            )
        }),
        ("Conversion Tracking", {
            "fields": (
                "conversion_count",
                "last_conversion_at",
            )
        }),
        ("Metadata", {
            "fields": (
                "assigned_at",
            ),
            "classes": ("collapse",),
        }),
    )
    
    autocomplete_fields = ["test", "user"]
    
    ordering = ["-assigned_at"]
    
    def user_display(self, obj):
        """Display user with link."""
        if obj.user:
            return format_html(
                '<a href="/admin/accounts/customuser/{}/change/">{}</a>',
                obj.user.id,
                obj.user.email
            )
        return format_html('<span style="color: #999;">Anonymous</span>')
    user_display.short_description = "User"
    user_display.admin_order_field = "user__email"
    
    def session_id_display(self, obj):
        """Display truncated session ID."""
        if obj.session_id:
            return format_html(
                '<span title="{}">{}</span>',
                obj.session_id,
                obj.session_id[:30] + "..." if len(obj.session_id) > 30 else obj.session_id
            )
        return format_html('<span style="color: #999;">—</span>')
    session_id_display.short_description = "Session ID"
    
    def variant_display(self, obj):
        """Display variant with color."""
        colors = {"A": "#4CAF50", "B": "#2196F3"}
        color = colors.get(obj.variant, "#999")
        variant_name = (
            obj.test.variant_a_name if obj.variant == "A"
            else obj.test.variant_b_name
        )
        return format_html(
            '<span style="background-color: {}; color: white; padding: 3px 8px; '
            'border-radius: 3px; font-weight: bold;">{} ({})</span>',
            color,
            obj.variant,
            variant_name
        )
    variant_display.short_description = "Variant"
    variant_display.admin_order_field = "variant"

