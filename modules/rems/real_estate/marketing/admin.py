from django.contrib import admin
# Import only models that actually exist
from .models import (
    AssetLibrary, ContentBrief, CreativeTemplate, BrandRule,
    MarketingSchedule, TakedownRequest, DriftReport,
    PlatformConnection, TokenRotationLog
)


@admin.register(AssetLibrary)
class AssetLibraryAdmin(admin.ModelAdmin):
    list_display = ['name', 'asset_type', 'status', 'created_at']
    list_filter = ['asset_type', 'status', 'created_at']
    search_fields = ['name', 'description']


@admin.register(ContentBrief)
class ContentBriefAdmin(admin.ModelAdmin):
    list_display = ['title', 'status', 'created_at', 'created_by']
    list_filter = ['status', 'created_at']
    search_fields = ['title', 'description']


@admin.register(CreativeTemplate)
class CreativeTemplateAdmin(admin.ModelAdmin):
    list_display = ['name', 'template_type', 'is_active', 'created_at']
    list_filter = ['template_type', 'is_active']
    search_fields = ['name', 'description']


@admin.register(BrandRule)
class BrandRuleAdmin(admin.ModelAdmin):
    list_display = ['rule_name', 'rule_type', 'is_active', 'created_at']
    list_filter = ['rule_type', 'is_active']
    search_fields = ['rule_name', 'description']


@admin.register(MarketingSchedule)
class MarketingScheduleAdmin(admin.ModelAdmin):
    list_display = ['name', 'schedule_type', 'status', 'created_at']
    list_filter = ['schedule_type', 'status']
    search_fields = ['name']


@admin.register(TakedownRequest)
class TakedownRequestAdmin(admin.ModelAdmin):
    list_display = ['content_id', 'platform', 'status', 'requested_at']
    list_filter = ['platform', 'status', 'requested_at']
    search_fields = ['content_id', 'reason']


@admin.register(DriftReport)
class DriftReportAdmin(admin.ModelAdmin):
    list_display = ['report_id', 'report_type', 'created_at']
    list_filter = ['report_type', 'created_at']
    search_fields = ['report_id']


@admin.register(PlatformConnection)
class PlatformConnectionAdmin(admin.ModelAdmin):
    list_display = ['display_name', 'platform', 'is_active', 'created_at']
    list_filter = ['platform', 'is_active']
    search_fields = ['display_name', 'platform_account_id']


@admin.register(TokenRotationLog)
class TokenRotationLogAdmin(admin.ModelAdmin):
    list_display = ['connection', 'operation', 'requested_by', 'created_at']
    list_filter = ['operation', 'created_at']
    search_fields = ['connection__display_name']
    readonly_fields = ['connection', 'operation', 'previous_scopes', 'new_scopes']
