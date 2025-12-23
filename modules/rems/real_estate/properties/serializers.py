from rest_framework import serializers
from .models import Project, Parcel, Plot


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id",
            "public_id",
            "name",
            "description",
            "slug",
            "county",
            "sub_county",
            "ward",
            "latitude",
            "longitude",
            "is_active",
            "created_at",
            "updated_at",
        ]


class PlotSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plot
        fields = [
            "id",
            "public_id",
            "project",
            "plot_number",
            "size_sqm",
            "status",
            "status_changed_at",
            "coordinates",
            "google_place_id",
            "readiness_checklist",
            "listing_readiness_gate_passed",
            "listing_readiness_passed_at",
            "created_at",
            "updated_at",
        ]
        read_only_fields = ("id", "public_id", "status_changed_at", "created_at", "updated_at")


class ParcelSerializer(serializers.ModelSerializer):
    class Meta:
        model = Parcel
        fields = [
            "id",
            "public_id",
            "title_deed_number",
            "locality",
            "size_acres",
            "price_kes",
            "availability_status",
            "tenure",
            "beaconed",
            "has_title_deed",
            "geojson",
            "created_at",
            "updated_at",
        ]


