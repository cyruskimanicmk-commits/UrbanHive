from django.contrib import admin
from django.utils.html import format_html
from .models import Company, Campaign, Lead, WebhookLog


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    """Admin configuration for Company model."""
    
    list_display = ("name", "industry", "city", "country", "email", "created_at", "is_deleted")
    list_filter = ("industry", "country", "is_deleted", "created_at")
    search_fields = ("name", "website", "email", "city", "country")
    readonly_fields = ("created_at", "updated_at", "deleted_at")
    fieldsets = (
        ("Company Information", {
            "fields": ("name", "website", "industry", "employee_count")
        }),
        ("Contact Information", {
            "fields": ("email", "phone", "address", "city", "state", "country", "postal_code")
        }),
        ("Metadata", {
            "fields": ("created_at", "updated_at", "is_deleted", "deleted_at"),
            "classes": ("collapse",)
        }),
    )
    
    actions = ["restore_selected"]
    
    def restore_selected(self, request, queryset):
        """Admin action to restore soft-deleted companies."""
        for company in queryset:
            company.restore()
        self.message_user(request, f"{queryset.count()} companies restored successfully.")
    restore_selected.short_description = "Restore selected companies"
    
    def get_queryset(self, request):
        """Override to show all objects including deleted ones."""
        return self.model.all_objects.get_queryset()


@admin.register(Campaign)
class CampaignAdmin(admin.ModelAdmin):
    """Admin configuration for Campaign model."""
    
    list_display = ("name", "campaign_type", "status", "start_date", "end_date", "budget", "created_at", "is_deleted")
    list_filter = ("campaign_type", "status", "is_deleted", "start_date", "created_at")
    search_fields = ("name", "description")
    readonly_fields = ("created_at", "updated_at", "deleted_at")
    fieldsets = (
        ("Campaign Information", {
            "fields": ("name", "description", "campaign_type", "status")
        }),
        ("Dates & Budget", {
            "fields": ("start_date", "end_date", "budget")
        }),
        ("Metadata", {
            "fields": ("created_at", "updated_at", "is_deleted", "deleted_at"),
            "classes": ("collapse",)
        }),
    )
    
    actions = ["restore_selected"]
    
    def restore_selected(self, request, queryset):
        """Admin action to restore soft-deleted campaigns."""
        for campaign in queryset:
            campaign.restore()
        self.message_user(request, f"{queryset.count()} campaigns restored successfully.")
    restore_selected.short_description = "Restore selected campaigns"
    
    def get_queryset(self, request):
        """Override to show all objects including deleted ones."""
        return self.model.all_objects.get_queryset()


@admin.register(Lead)
class LeadAdmin(admin.ModelAdmin):
    """Admin configuration for Lead model."""
    
    list_display = (
        "name",
        "email",
        "phone",
        "company_display",
        "lead_source",
        "consent_status",
        "status",
        "synced_to_hubspot",
        "hubspot_contact_id",
        "synced_to_google_ads",
        "created_at",
        "is_deleted",
    )
    list_filter = (
        "lead_source",
        "consent_status",
        "status",
        "is_deleted",
        "synced_to_hubspot",
        "synced_to_google_ads",
        "campaign",
        "created_at",
    )
    search_fields = ("name", "email", "phone", "company__name", "notes", "hubspot_contact_id", "gclid")
    readonly_fields = (
        "created_at",
        "updated_at",
        "deleted_at",
        "hubspot_synced_at",
        "hubspot_sync_error",
        "google_ads_converted_at",
        "google_ads_conversion_error",
    )
    fieldsets = (
        ("Lead Information", {
            "fields": ("name", "email", "phone")
        }),
        ("Relationships", {
            "fields": ("company", "campaign", "lead_source")
        }),
        ("Status & Consent", {
            "fields": ("status", "consent_status")
        }),
                ("CRM Integration", {
                    "fields": (
                        "hubspot_contact_id",
                        "synced_to_hubspot",
                        "hubspot_synced_at",
                        "hubspot_sync_error",
                    ),
                    "classes": ("collapse",)
                }),
                ("Google Ads Integration", {
                    "fields": (
                        "gclid",
                        "synced_to_google_ads",
                        "google_ads_converted_at",
                        "google_ads_conversion_error",
                    ),
                    "classes": ("collapse",)
                }),
        ("Additional Information", {
            "fields": ("notes",),
            "classes": ("collapse",)
        }),
        ("Metadata", {
            "fields": ("created_at", "updated_at", "is_deleted", "deleted_at"),
            "classes": ("collapse",)
        }),
    )
    autocomplete_fields = ["company", "campaign"]
    
    def company_display(self, obj):
        """Display company name with link."""
        if obj.company:
            return format_html(
                '<a href="/admin/leads/company/{}/change/">{}</a>',
                obj.company.id,
                obj.company.name
            )
        return "-"
    company_display.short_description = "Company"
    
    actions = ["restore_selected"]
    
    def restore_selected(self, request, queryset):
        """Admin action to restore soft-deleted leads."""
        for lead in queryset:
            lead.restore()
        self.message_user(request, f"{queryset.count()} leads restored successfully.")
    restore_selected.short_description = "Restore selected leads"
    
    def get_queryset(self, request):
        """Override to show all objects including deleted ones."""
        return self.model.all_objects.get_queryset()


@admin.register(WebhookLog)
class WebhookLogAdmin(admin.ModelAdmin):
    """Admin configuration for WebhookLog model."""
    
    list_display = (
        "source",
        "event_type",
        "signature_valid",
        "processed",
        "lead_link",
        "ip_address",
        "created_at",
    )
    list_filter = (
        "source",
        "event_type",
        "signature_valid",
        "processed",
        "created_at",
    )
    search_fields = (
        "event_type",
        "ip_address",
        "lead_updated__email",
        "lead_updated__name",
        "error_message",
    )
    readonly_fields = (
        "source",
        "event_type",
        "payload_display",
        "signature",
        "signature_valid",
        "ip_address",
        "user_agent",
        "processed",
        "error_message",
        "lead_updated",
        "created_at",
    )
    fieldsets = (
        ("Webhook Information", {
            "fields": ("source", "event_type", "created_at")
        }),
        ("Security", {
            "fields": ("signature", "signature_valid", "ip_address", "user_agent")
        }),
        ("Payload", {
            "fields": ("payload_display",),
            "classes": ("collapse",)
        }),
        ("Processing", {
            "fields": ("processed", "lead_updated", "error_message")
        }),
    )
    date_hierarchy = "created_at"
    ordering = ["-created_at"]
    
    def lead_link(self, obj):
        """Display lead link if updated."""
        if obj.lead_updated:
            return format_html(
                '<a href="/admin/leads/lead/{}/change/">{}</a>',
                obj.lead_updated.id,
                obj.lead_updated.email
            )
        return "-"
    lead_link.short_description = "Lead Updated"
    
    def payload_display(self, obj):
        """Display payload in a readable format."""
        import json
        return format_html(
            '<pre style="background: #f5f5f5; padding: 10px; border-radius: 4px; max-height: 400px; overflow: auto;">{}</pre>',
            json.dumps(obj.payload, indent=2)
        )
    payload_display.short_description = "Payload"
