from django.contrib import admin
from .models import Project, Parcel, Plot, PlotStatusHistory


@admin.register(Project)
class ProjectAdmin(admin.ModelAdmin):
    list_display = ("name", "county", "sub_county", "is_active", "created_at")
    search_fields = ("name", "county", "sub_county")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Parcel)
class ParcelAdmin(admin.ModelAdmin):
    list_display = (
        "title_deed_number",
        "locality",
        "size_acres",
        "price_kes",
        "availability_status",
        "has_title_deed",
        "beaconed",
    )
    list_filter = ("availability_status", "tenure", "locality")
    search_fields = ("title_deed_number",)


@admin.register(Plot)
class PlotAdmin(admin.ModelAdmin):
    list_display = ("project", "plot_number", "status", "size_sqm", "listing_readiness_gate_passed", "updated_at")
    list_filter = ("status", "listing_readiness_gate_passed", "project")
    search_fields = ("plot_number", "project__name")


@admin.register(PlotStatusHistory)
class PlotStatusHistoryAdmin(admin.ModelAdmin):
    list_display = ("plot", "from_status", "to_status", "changed_by", "created_at")
    list_filter = ("to_status",)
    search_fields = ("plot__plot_number", "plot__project__name")
