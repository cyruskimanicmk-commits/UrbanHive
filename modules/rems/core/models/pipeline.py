"""
End-to-end pipeline and stage gate rules.
One shared pipeline from lead capture to title handover.
"""
import uuid
from django.db import models
from django.contrib.contenttypes.models import ContentType
from django.contrib.contenttypes.fields import GenericForeignKey
from django.conf import settings


class PipelineStage(models.Model):
    """
    Pipeline stage definition with required inputs and validation rules.
    """
    
    STAGE_TYPES = [
        ("lead_capture", "Lead Capture"),
        ("qualification", "Qualification"),
        ("site_visit", "Site Visit"),
        ("offer", "Offer"),
        ("reservation", "Reservation"),
        ("kyc_verification", "KYC Verification"),
        ("payment_schedule", "Payment Schedule"),
        ("contract_generation", "Contract Generation"),
        ("contract_signing", "Contract Signing"),
        ("payment_collection", "Payment Collection"),
        ("due_diligence", "Due Diligence"),
        ("title_preparation", "Title Preparation"),
        ("title_release", "Title Release"),
        ("handover", "Handover"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=255)
    stage_type = models.CharField(max_length=50, choices=STAGE_TYPES, unique=True)
    order = models.PositiveIntegerField(default=0)
    description = models.TextField(blank=True)
    
    # Stage owner
    default_owner_role = models.CharField(max_length=100, blank=True)  # e.g., "Sales Agent", "Finance"
    
    # Required inputs (JSON schema)
    required_inputs = models.JSONField(default=list, blank=True)  # e.g., ["visit_notes", "offer_letter"]
    
    # Validation rules
    validation_rules = models.JSONField(default=dict, blank=True)
    
    # Gate rules
    cannot_advance_without = models.JSONField(default=list, blank=True)  # List of required conditions
    
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "pipeline_stages"
        ordering = ["order"]
        indexes = [
            models.Index(fields=["stage_type"]),
            models.Index(fields=["order"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return self.name


class PipelineInstance(models.Model):
    """
    Instance of pipeline for a specific business object (Lead, Booking, etc.).
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    
    # Generic foreign key to the object in the pipeline
    content_type = models.ForeignKey(ContentType, on_delete=models.CASCADE)
    object_id = models.UUIDField()
    content_object = GenericForeignKey("content_type", "object_id")
    
    # Current stage
    current_stage = models.ForeignKey(
        PipelineStage,
        on_delete=models.PROTECT,
        related_name="instances"
    )
    current_stage_owner = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name="owned_pipelines"
    )
    
    # Stage data
    stage_data = models.JSONField(default=dict, blank=True)  # Stores inputs for each stage
    
    # Status
    is_complete = models.BooleanField(default=False)
    completed_at = models.DateTimeField(null=True, blank=True)
    
    # Metadata
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)
    
    class Meta:
        db_table = "pipeline_instances"
        indexes = [
            models.Index(fields=["content_type", "object_id"]),
            models.Index(fields=["current_stage"]),
            models.Index(fields=["is_complete"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"Pipeline for {self.content_object} - {self.current_stage.name}"
    
    def can_advance_to_stage(self, target_stage):
        """Check if pipeline can advance to target stage."""
        # Check if all required inputs are complete
        if target_stage.required_inputs:
            for required_input in target_stage.required_inputs:
                if required_input not in self.stage_data.get(str(self.current_stage.id), {}):
                    return False, f"Required input missing: {required_input}"
        
        # Check gate rules
        for gate_rule in target_stage.cannot_advance_without:
            if not self._check_gate_rule(gate_rule):
                return False, f"Gate rule not met: {gate_rule}"
        
        return True, None
    
    def _check_gate_rule(self, gate_rule):
        """Check if a gate rule is satisfied."""
        # Example gate rules:
        # - "kyc_verified": Check if KYC is verified
        # - "due_diligence_complete": Check if due diligence is complete
        # - "payment_schedule_met": Check if payment schedule is met
        
        rule_type = gate_rule.get("type")
        rule_value = gate_rule.get("value")
        
        if rule_type == "kyc_verified":
            # Check if KYC is verified in stage data
            return self.stage_data.get("kyc_verified", False)
        elif rule_type == "due_diligence_complete":
            # Check if due diligence is complete
            return self.stage_data.get("due_diligence_complete", False)
        elif rule_type == "payment_schedule_met":
            # Check if payment schedule is met
            return self.stage_data.get("payment_schedule_met", False)
        elif rule_type == "title_search_complete":
            # Check if title search is complete
            return self.stage_data.get("title_search_complete", False)
        elif rule_type == "title_search_certificate_verified":
            # Check if title search certificate is verified
            return self.stage_data.get("title_search_certificate_verified", False)
        
        return False
    
    def advance_to_stage(self, target_stage, owner=None):
        """Advance pipeline to next stage."""
        can_advance, reason = self.can_advance_to_stage(target_stage)
        if not can_advance:
            raise ValueError(f"Cannot advance to stage: {reason}")
        
        # Create audit event
        PipelineAuditEvent.objects.create(
            pipeline_instance=self,
            from_stage=self.current_stage,
            to_stage=target_stage,
            changed_by=owner or self.current_stage_owner,
            change_data=self.stage_data.get(str(self.current_stage.id), {})
        )
        
        # Update stage
        self.current_stage = target_stage
        if owner:
            self.current_stage_owner = owner
        self.save()
        
        # Update customer timeline
        self._update_customer_timeline(target_stage)
    
    def _update_customer_timeline(self, stage):
        """Update customer timeline with stage change."""
        # This would create a timeline entry for the customer
        # Implementation depends on your timeline model
        pass


class PipelineAuditEvent(models.Model):
    """
    Immutable audit event for pipeline stage changes.
    """
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    pipeline_instance = models.ForeignKey(
        PipelineInstance,
        on_delete=models.CASCADE,
        related_name="audit_events"
    )
    from_stage = models.ForeignKey(
        PipelineStage,
        on_delete=models.PROTECT,
        related_name="audit_events_from",
        null=True,
        blank=True
    )
    to_stage = models.ForeignKey(
        PipelineStage,
        on_delete=models.PROTECT,
        related_name="audit_events_to"
    )
    changed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True)
    change_data = models.JSONField(default=dict, blank=True)
    timestamp = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "pipeline_audit_events"
        indexes = [
            models.Index(fields=["pipeline_instance", "timestamp"]),
            models.Index(fields=["timestamp"]),
        ]
        app_label = "core"
    
    def __str__(self):
        return f"{self.pipeline_instance} - {self.from_stage} → {self.to_stage}"


class StageGateRule(models.Model):
    """
    Stage gate rules that must be satisfied before advancing.
    """
    
    RULE_TYPES = [
        ("kyc_verified", "KYC Verified"),
        ("due_diligence_complete", "Due Diligence Complete"),
        ("payment_schedule_met", "Payment Schedule Met"),
        ("title_release_approved", "Title Release Approved"),
        ("statutory_payments_complete", "Statutory Payments Complete"),
        ("subdivision_pathway_confirmed", "Subdivision Pathway Confirmed"),
        ("title_search_complete", "Title Search Complete"),
        ("title_search_certificate_verified", "Title Search Certificate Verified"),
    ]
    
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    stage = models.ForeignKey(
        PipelineStage,
        on_delete=models.CASCADE,
        related_name="gate_rules"
    )
    rule_type = models.CharField(max_length=50, choices=RULE_TYPES)
    rule_config = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = "stage_gate_rules"
        unique_together = [["stage", "rule_type"]]
        app_label = "core"
    
    def __str__(self):
        return f"{self.stage.name} - {self.get_rule_type_display()}"

