from django.db import models


class Project(models.Model):
    name = models.CharField(max_length=255)
    slug = models.SlugField(max_length=255, unique=True)
    description = models.TextField(blank=True)
    county = models.CharField(max_length=100)
    sub_county = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self) -> str:
        return self.name


class Parcel(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="parcels")
    parcel_number = models.CharField(max_length=100)
    title_number = models.CharField(max_length=150, blank=True)
    acreage = models.DecimalField(max_digits=10, decimal_places=2)
    size_sqm = models.DecimalField(max_digits=12, decimal_places=2, null=True, blank=True)
    price_kes = models.DecimalField(max_digits=12, decimal_places=2)
    tenure = models.CharField(max_length=20, choices=(
        ("freehold", "Freehold"),
        ("leasehold", "Leasehold"),
    ))
    availability_status = models.CharField(max_length=20, choices=(
        ("available", "Available"),
        ("reserved", "Reserved"),
        ("sold", "Sold"),
    ), default="available")
    beaconed = models.BooleanField(default=False)
    has_title_deed = models.BooleanField(default=False)
    geojson = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("project", "parcel_number")
        indexes = [
            models.Index(fields=["availability_status"]),
            models.Index(fields=["project", "availability_status"]),
        ]

    def __str__(self) -> str:
        return f"{self.project.name} - {self.parcel_number}"


class ParcelImage(models.Model):
    parcel = models.ForeignKey(Parcel, on_delete=models.CASCADE, related_name="images")
    url = models.URLField()
    alt_text = models.CharField(max_length=255, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ParcelDocument(models.Model):
    parcel = models.ForeignKey(Parcel, on_delete=models.CASCADE, related_name="documents")
    name = models.CharField(max_length=255)
    url = models.URLField()
    created_at = models.DateTimeField(auto_now_add=True)


class SiteVisit(models.Model):
    project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="site_visits")
    lead = models.ForeignKey("leads.Lead", on_delete=models.SET_NULL, null=True, blank=True)
    scheduled_at = models.DateTimeField()
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self) -> str:
        return f"Visit to {self.project.name} on {self.scheduled_at:%Y-%m-%d}"


