import uuid
from django.conf import settings
from django.db import models


class Parcel(models.Model):
    """
    Legal parcel; carries immutable legal facts and location.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    public_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    title_deed_number = models.CharField(max_length=100, unique=True)
    locality = models.ForeignKey('core.Locality', on_delete=models.CASCADE)
    size_acres = models.DecimalField(max_digits=10, decimal_places=2)
    price_kes = models.DecimalField(max_digits=15, decimal_places=2, null=True, blank=True)
    availability_status = models.CharField(
        max_length=20,
        choices=[
            ("available", "Available"),
            ("reserved", "Reserved"),
            ("sold_pending", "Sold Pending"),
            ("sold_complete", "Sold Complete"),
            ("blocked", "Blocked"),
        ],
        default="available",
    )
    tenure = models.CharField(max_length=50, blank=True)
    beaconed = models.BooleanField(default=False)
    has_title_deed = models.BooleanField(default=False)
    geojson = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return f"Parcel {self.title_deed_number}"

    class Meta:
        app_label = "properties"


class Project(models.Model):
    """
    Development grouping parcels/plots; marketing separate from legal.
    """

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    public_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    name = models.CharField(max_length=255)
    description = models.TextField(blank=True)
    slug = models.SlugField(max_length=255, unique=True)
    county = models.CharField(max_length=100, blank=True)
    sub_county = models.CharField(max_length=100, blank=True)
    ward = models.CharField(max_length=100, blank=True)
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)
    is_active = models.BooleanField(default=True)
    parcel = models.ForeignKey(Parcel, on_delete=models.CASCADE)
    developer = models.CharField(max_length=255)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    def __str__(self):
        return self.name

    class Meta:
        app_label = "properties"


class Plot(models.Model):
    """
    Sellable unit tied to a parcel/project; legal facts separate from listing copy.
    """

    class Status(models.TextChoices):
        DRAFT = "draft", "Draft"
        READY = "ready", "Ready"
        AVAILABLE = "available", "Available"
        RESERVED = "reserved", "Reserved"
        CONTRACTED = "contracted", "Contracted"
        TRANSFER_READY = "transfer_ready", "Transfer Ready"
        TRANSFERRED = "transferred", "Transferred"
        BLOCKED = "blocked", "Blocked"
        ARCHIVED = "archived", "Archived"

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    public_id = models.UUIDField(default=uuid.uuid4, editable=False, unique=True)
    project = models.ForeignKey(Project, on_delete=models.CASCADE)
    plot_number = models.CharField(max_length=50)
    size_sqm = models.DecimalField(max_digits=10, decimal_places=2)
    status = models.CharField(max_length=20, choices=Status.choices, default=Status.DRAFT)
    status_changed_at = models.DateTimeField(auto_now=True)

    # Geo / location fidelity
    coordinates = models.JSONField(null=True, blank=True)  # GeoJSON
    google_place_id = models.CharField(max_length=255, blank=True)

    # Operational readiness
    readiness_checklist = models.JSONField(default=dict, blank=True)
    listing_readiness_gate_passed = models.BooleanField(default=False)
    listing_readiness_passed_at = models.DateTimeField(null=True, blank=True)
    listing_readiness_passed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="plots_listing_gate_passed",
    )

    # Auditing
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ('project', 'plot_number')
        indexes = [
            models.Index(fields=["project", "plot_number"]),
            models.Index(fields=["status"]),
        ]
        app_label = "properties"

    def __str__(self):
        return f"{self.project.name} - Plot {self.plot_number}"

    def transition_to(self, new_status: str, user=None, reason: str = "", checklist_snapshot=None):
        """
        Guarded status transition with audit trail.
        """
        if new_status == self.status:
            return

        allowed = {
            self.Status.DRAFT: {self.Status.READY, self.Status.BLOCKED},
            self.Status.READY: {self.Status.AVAILABLE, self.Status.BLOCKED},
            self.Status.AVAILABLE: {self.Status.RESERVED, self.Status.BLOCKED},
            self.Status.RESERVED: {self.Status.CONTRACTED, self.Status.AVAILABLE, self.Status.BLOCKED},
            self.Status.CONTRACTED: {self.Status.TRANSFER_READY, self.Status.BLOCKED},
            self.Status.TRANSFER_READY: {self.Status.TRANSFERRED, self.Status.BLOCKED},
            self.Status.TRANSFERRED: set(),
            self.Status.BLOCKED: {self.Status.READY, self.Status.ARCHIVED},
            self.Status.ARCHIVED: set(),
        }

        if new_status not in allowed.get(self.status, set()):
            raise ValueError(f"Transition from {self.status} to {new_status} is not allowed.")

        # Gate checks for key transitions
        if new_status == self.Status.RESERVED and not self.listing_readiness_gate_passed:
            raise ValueError("Plot has not passed listing readiness gate; cannot reserve.")

        old_status = self.status
        self.status = new_status
        self.save(update_fields=["status", "status_changed_at", "updated_at"])

        PlotStatusHistory.objects.create(
            plot=self,
            from_status=old_status or "",
            to_status=new_status,
            changed_by=user,
            reason=reason,
            checklist_snapshot=checklist_snapshot or self.readiness_checklist,
        )


class PlotStatusHistory(models.Model):
    """
    Immutable audit of plot status transitions.
    """

    plot = models.ForeignKey(Plot, on_delete=models.CASCADE, related_name="status_history")
    from_status = models.CharField(max_length=20, choices=Plot.Status.choices, blank=True)
    to_status = models.CharField(max_length=20, choices=Plot.Status.choices)
    changed_by = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True
    )
    reason = models.TextField(blank=True)
    checklist_snapshot = models.JSONField(default=dict, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]
        indexes = [
            models.Index(fields=["plot", "created_at"]),
            models.Index(fields=["to_status"]),
        ]
        app_label = "properties"

    def __str__(self):
        return f"{self.plot} {self.from_status}->{self.to_status} at {self.created_at:%Y-%m-%d}"


# Keep existing additional models if needed
# class ParcelImage(models.Model):
#     parcel = models.ForeignKey(Parcel, on_delete=models.CASCADE, related_name="images")
#     url = models.URLField()
#     alt_text = models.CharField(max_length=255, blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)

# class ParcelDocument(models.Model):
#     parcel = models.ForeignKey(Parcel, on_delete=models.CASCADE, related_name="documents")
#     name = models.CharField(max_length=255)
#     url = models.URLField()
#     created_at = models.DateTimeField(auto_now_add=True)

# class SiteVisit(models.Model):
#     project = models.ForeignKey(Project, on_delete=models.CASCADE, related_name="site_visits")
#     lead = models.ForeignKey("leads.Lead", on_delete=models.SET_NULL, null=True, blank=True)
#     scheduled_at = models.DateTimeField()
#     notes = models.TextField(blank=True)
#     created_at = models.DateTimeField(auto_now_add=True)

#     def __str__(self) -> str:
#         return f"Visit to {self.project.name} on {self.scheduled_at:%Y-%m-%d}"


