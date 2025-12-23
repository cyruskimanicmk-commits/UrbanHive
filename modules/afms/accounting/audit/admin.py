"""
Admin configuration for AuditLog model.
"""
from django.contrib import admin
from django.utils.html import format_html
from django.db.models import Q
from .models import AuditLog


@admin.register(AuditLog)
class AuditLogAdmin(admin.ModelAdmin):
    """Admin configuration for AuditLog model."""
    
    list_display = (
        "timestamp_display",
        "method_path_display",
        "user_display",
        "ip_display",
        "status_code_display",
        "response_time_display",
        "error_display",
    )
    
    list_filter = (
        "request_method",
        "response_status_code",
        "timestamp",
        ("user", admin.RelatedOnlyFieldListFilter),
    )
    
    search_fields = (
        "request_path",
        "request_query_string",
        "request_ip",
        "user__email",
        "error_message",
        "request_user_agent",
    )
    
    readonly_fields = (
        "user",
        "user_id",
        "request_method",
        "request_path",
        "request_query_string",
        "request_ip",
        "request_user_agent",
        "response_status_code",
        "response_time_ms",
        "request_body_display",
        "response_body_display",
        "error_message",
        "metadata_display",
        "timestamp",
    )
    
    fieldsets = (
        ("Request Information", {
            "fields": (
                "request_method",
                "request_path",
                "request_query_string",
                "timestamp",
            )
        }),
        ("User Information", {
            "fields": ("user", "user_id", "request_ip", "request_user_agent")
        }),
        ("Response Information", {
            "fields": (
                "response_status_code",
                "response_time_ms",
                "error_message",
            )
        }),
        ("Request/Response Data", {
            "fields": ("request_body_display", "response_body_display", "metadata_display"),
            "classes": ("collapse",)
        }),
    )
    
    date_hierarchy = "timestamp"
    ordering = ["-timestamp"]
    list_per_page = 100
    
    def timestamp_display(self, obj):
        """Display timestamp in readable format."""
        return obj.timestamp.strftime("%Y-%m-%d %H:%M:%S")
    timestamp_display.short_description = "Timestamp"
    timestamp_display.admin_order_field = "timestamp"
    
    def method_path_display(self, obj):
        """Display HTTP method and path with color coding."""
        method_color = {
            "GET": "#4CAF50",
            "POST": "#2196F3",
            "PUT": "#FF9800",
            "PATCH": "#FF9800",
            "DELETE": "#F44336",
        }.get(obj.request_method, "#757575")
        
        return format_html(
            '<span style="background-color: {}; color: white; padding: 2px 6px; border-radius: 3px; font-weight: bold; margin-right: 5px;">{}</span>{}',
            method_color,
            obj.request_method,
            obj.request_path[:50] + ("..." if len(obj.request_path) > 50 else "")
        )
    method_path_display.short_description = "Method / Path"
    
    def user_display(self, obj):
        """Display user with link."""
        if obj.user_id:
            if obj.user:
                return format_html(
                    '<a href="/admin/accounts/customuser/{}/change/">User {}</a>',
                    obj.user_id,
                    obj.user_id
                )
            return f"User {obj.user_id} (deleted)"
        return format_html('<span style="color: #999;">Anonymous</span>')
    user_display.short_description = "User"
    user_display.admin_order_field = "user_id"
    
    def ip_display(self, obj):
        """Display IP address."""
        return obj.request_ip or "-"
    ip_display.short_description = "IP Address"
    
    def status_code_display(self, obj):
        """Display status code with color coding."""
        if obj.is_success:
            color = "#4CAF50"  # Green
        elif obj.is_error:
            if 400 <= obj.response_status_code < 500:
                color = "#FF9800"  # Orange
            else:
                color = "#F44336"  # Red
        else:
            color = "#757575"  # Gray
        
        return format_html(
            '<span style="color: {}; font-weight: bold;">{}</span>',
            color,
            obj.response_status_code
        )
    status_code_display.short_description = "Status"
    status_code_display.admin_order_field = "response_status_code"
    
    def response_time_display(self, obj):
        """Display response time with color coding."""
        if obj.response_time_ms is None:
            return "-"
        
        if obj.response_time_ms < 500:
            color = "#4CAF50"  # Green
        elif obj.response_time_ms < 2000:
            color = "#FF9800"  # Orange
        else:
            color = "#F44336"  # Red
        
        return format_html(
            '<span style="color: {};">{}</span>',
            color,
            obj.duration_display
        )
    response_time_display.short_description = "Response Time"
    response_time_display.admin_order_field = "response_time_ms"
    
    def error_display(self, obj):
        """Display error if present."""
        if obj.error_message:
            return format_html(
                '<span style="color: #F44336;" title="{}">{}</span>',
                obj.error_message,
                "Error"
            )
        return "-"
    error_display.short_description = "Error"
    
    def request_body_display(self, obj):
        """Display request body in readable format."""
        if obj.request_body:
            import json
            return format_html(
                '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 400px; overflow: auto;">{}</pre>',
                json.dumps(obj.request_body, indent=2)
            )
        return "No request body"
    request_body_display.short_description = "Request Body"
    
    def response_body_display(self, obj):
        """Display response body in readable format."""
        if obj.response_body:
            try:
                import json
                parsed = json.loads(obj.response_body)
                return format_html(
                    '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 400px; overflow: auto;">{}</pre>',
                    json.dumps(parsed, indent=2)
                )
            except json.JSONDecodeError:
                return format_html(
                    '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 400px; overflow: auto;">{}</pre>',
                    obj.response_body[:1000]
                )
        return "No response body"
    response_body_display.short_description = "Response Body"
    
    def metadata_display(self, obj):
        """Display metadata in readable format."""
        if obj.metadata:
            import json
            return format_html(
                '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 200px; overflow: auto;">{}</pre>',
                json.dumps(obj.metadata, indent=2)
            )
        return "No metadata"
    metadata_display.short_description = "Metadata"
    
    def get_queryset(self, request):
        """Optimize queryset by selecting related user."""
        return super().get_queryset(request).select_related("user")
    
    def has_add_permission(self, request):
        """Disable adding audit logs manually (should only be created by middleware)."""
        return False
    
    def has_change_permission(self, request, obj=None):
        """Disable editing audit logs (they should be immutable)."""
        return False

