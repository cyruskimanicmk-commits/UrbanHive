from django.contrib import admin
from .models import Project, Parcel, SiteVisit


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "county", "sub_county", "is_active", "created_at")
    search_fields = ("name", "county", "sub_county")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Parcel)
class ParcelAdmin(admin.ModelAdmin):
    list_display = (
        "project",
        "parcel_number",
        "acreage",
        "price_kes",
        "availability_status",
        "has_title_deed",
        "beaconed",
    )
    list_filter = ("availability_status", "tenure", "project")
    search_fields = ("parcel_number", "title_number", "project__name")


@admin.register(SiteVisit)
class SiteVisitAdmin(admin.ModelAdmin):
    list_display = ("project", "lead", "scheduled_at", "created_at")
    list_filter = ("project",)


