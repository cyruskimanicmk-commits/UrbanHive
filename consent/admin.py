from django.contrib import admin
from django.utils.html import format_html
from django.urls import reverse
from django.utils.safestring import mark_safe
from .models import Consent


@admin.register(Consent)
class ConsentAdmin(admin.ModelAdmin):
    """Admin configuration for Consent model."""
    
    list_display = (
        "user_email",
        "consent_type",
        "status",
        "timestamp",
        "ip_address",
        "is_active_badge",
        "expires_at",
    )
    list_filter = (
        "consent_type",
        "status",
        "timestamp",
        "expires_at",
    )
    search_fields = (
        "user__email",
        "user__first_name",
        "user__last_name",
        "ip_address",
        "user_agent",
    )
    readonly_fields = (
        "timestamp",
        "user",
        "consent_type",
        "status",
        "ip_address",
        "user_agent",
        "metadata_display",
    )
    fieldsets = (
        ("User Information", {
            "fields": ("user",)
        }),
        ("Consent Details", {
            "fields": ("consent_type", "status", "timestamp")
        }),
        ("Tracking Information", {
            "fields": ("ip_address", "user_agent", "metadata_display"),
            "classes": ("collapse",)
        }),
        ("Expiration", {
            "fields": ("expires_at",),
            "classes": ("collapse",)
        }),
    )
    date_hierarchy = "timestamp"
    ordering = ["-timestamp"]
    
    def user_email(self, obj):
        """Display user email with link to user admin."""
        return format_html(
            '<a href="/admin/accounts/customuser/{}/change/">{}</a>',
            obj.user.id,
            obj.user.email
        )
    user_email.short_description = "User"
    user_email.admin_order_field = "user__email"
    
    def is_active_badge(self, obj):
        """Display active status with badge."""
        if obj.is_active:
            return format_html(
                '<span style="color: green; font-weight: bold;">✓ Active</span>'
            )
        elif obj.is_expired:
            return format_html(
                '<span style="color: red; font-weight: bold;">✗ Expired</span>'
            )
        else:
            return format_html(
                '<span style="color: orange; font-weight: bold;">- Inactive</span>'
            )
    is_active_badge.short_description = "Active Status"
    
    def metadata_display(self, obj):
        """Display metadata in a readable format."""
        if obj.metadata:
            import json
            return format_html(
                '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px;">{}</pre>',
                json.dumps(obj.metadata, indent=2)
            )
        return "-"
    metadata_display.short_description = "Metadata"
    
    def get_queryset(self, request):
        """Optimize queryset by selecting related user."""
        return super().get_queryset(request).select_related("user")
    
    actions = ["mark_as_expired"]
    
    def mark_as_expired(self, request, queryset):
        """Admin action to mark selected consents as expired."""
        from django.utils import timezone
        count = 0
        for consent in queryset:
            if consent.status != "expired":
                consent.status = "expired"
                if not consent.expires_at:
                    consent.expires_at = timezone.now()
                consent.save()
                count += 1
        self.message_user(request, f"{count} consent(s) marked as expired.")
    mark_as_expired.short_description = "Mark selected consents as expired"
    
    def changelist_view(self, request, extra_context=None):
        """Add export links to the changelist view."""
        extra_context = extra_context or {}
        export_url = reverse("consent:export_consents_csv")
        summary_url = reverse("consent:export_consents_summary_csv")
        extra_context["export_url"] = export_url
        extra_context["summary_url"] = summary_url
        return super().changelist_view(request, extra_context)
