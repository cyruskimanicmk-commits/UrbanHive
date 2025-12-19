from rest_framework import serializers
from .models import Project, Parcel, SiteVisit, ParcelImage, ParcelDocument


class ProjectSerializer(serializers.ModelSerializer):
    class Meta:
        model = Project
        fields = [
            "id",
            "name",
            "slug",
            "description",
            "county",
            "sub_county",
            "ward",
            "latitude",
            "longitude",
            "is_active",
            "created_at",
            "updated_at",
        ]


class ParcelSerializer(serializers.ModelSerializer):
    project = ProjectSerializer(read_only=True)
    images = serializers.SlugRelatedField(slug_field="url", many=True, read_only=True)
    documents = serializers.SlugRelatedField(slug_field="url", many=True, read_only=True)

    class Meta:
        model = Parcel
        fields = [
            "id",
            "project",
            "parcel_number",
            "title_number",
            "acreage",
            "size_sqm",
            "price_kes",
            "tenure",
            "availability_status",
            "beaconed",
            "has_title_deed",
            "images",
            "documents",
            "geojson",
            "created_at",
            "updated_at",
        ]


class SiteVisitSerializer(serializers.ModelSerializer):
    class Meta:
        model = SiteVisit
        fields = ["id", "project", "lead", "scheduled_at", "notes", "created_at"]


