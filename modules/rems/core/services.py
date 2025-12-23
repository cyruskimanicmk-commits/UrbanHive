"""
Service layer for core business logic workflows.
"""
from django.db import transaction
from django.utils import timezone
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class ReservationService:
    """Service for reservation management."""
    
    @staticmethod
    def check_and_release_expired() -> int:
        """Check and auto-release expired reservations."""
        from .models import Reservation, InventoryStatus
        
        expired_reservations = Reservation.objects.filter(
            status="active",
            expiry_date__lt=timezone.now()
        ).exclude(extension_approved=True)
        
        count = 0
        for reservation in expired_reservations:
            reservation.auto_release_if_expired()
            count += 1
        
        logger.info(f"Auto-released {count} expired reservations")
        return count
    
    @staticmethod
    @transaction.atomic
    def create_reservation(plot, customer, price_list, locked_price, expiry_date, created_by):
        """Create a new reservation."""
        from .models import Reservation, PlotInventory, InventoryStatus
        
        # Check if plot is available
        if plot.inventory.status != InventoryStatus.AVAILABLE:
            raise ValueError(f"Plot is not available. Current status: {plot.inventory.status}")
        
        # Create reservation
        reservation = Reservation.objects.create(
            plot=plot,
            customer=customer,
            price_list_version=price_list,
            locked_price=locked_price,
            expiry_date=expiry_date,
            created_by=created_by
        )
        
        # Update plot inventory status
        plot.inventory.status = InventoryStatus.RESERVED
        plot.inventory.save()
        
        logger.info(f"Created reservation {reservation.reservation_number} for plot {plot.plot_number}")
        return reservation


class ReceiptService:
    """Service for receipt management."""
    
    @staticmethod
    def post_receipt(receipt, user):
        """Post receipt (Finance only)."""
        from .models import Receipt
        
        # Check if user has finance permission
        # This would check user roles/permissions
        # For now, simplified check
        
        if receipt.status != "draft":
            raise ValueError("Only draft receipts can be posted")
        
        receipt.post(user)
        logger.info(f"Receipt {receipt.receipt_number} posted by {user.email}")
    
    @staticmethod
    def reverse_receipt(receipt, reason, reason_code, user):
        """Reverse receipt with reason."""
        if receipt.status != "posted":
            raise ValueError("Only posted receipts can be reversed")
        
        reversal = receipt.reverse(reason, reason_code, user)
        logger.info(f"Receipt {receipt.receipt_number} reversed by {user.email}")
        return reversal
    
    @staticmethod
    def mark_cleared(receipt, user):
        """Mark payment as cleared (Finance only)."""
        if receipt.status != "posted":
            raise ValueError("Only posted receipts can be marked as cleared")
        
        receipt.mark_cleared(user)
        logger.info(f"Receipt {receipt.receipt_number} marked as cleared by {user.email}")


class ApprovalService:
    """Service for approval workflows."""
    
    @staticmethod
    def create_approval_request(workflow_type, requested_by, content_object, request_data, reason):
        """Create an approval request."""
        from .models import ApprovalWorkflow, ApprovalRequest
        
        workflow = ApprovalWorkflow.objects.get(workflow_type=workflow_type, is_active=True)
        
        approval_request = ApprovalRequest.objects.create(
            workflow=workflow,
            requested_by=requested_by,
            content_object=content_object,
            request_data=request_data,
            reason=reason
        )
        
        logger.info(f"Created approval request {approval_request.id} for {workflow_type}")
        return approval_request


class PipelineService:
    """Service for pipeline management."""
    
    @staticmethod
    @transaction.atomic
    def advance_pipeline(pipeline_instance, target_stage, owner):
        """Advance pipeline to next stage."""
        can_advance, reason = pipeline_instance.can_advance_to_stage(target_stage)
        if not can_advance:
            raise ValueError(f"Cannot advance to stage: {reason}")
        
        pipeline_instance.advance_to_stage(target_stage, owner)
        logger.info(f"Pipeline {pipeline_instance.id} advanced to {target_stage.name}")


class PlotService:
    """Service for plot management."""
    
    @staticmethod
    def check_plot_readiness(plot, checked_by):
        """Check if plot is ready for sale."""
        from .models import PlotReadinessCheck
        
        readiness_check, _ = PlotReadinessCheck.objects.get_or_create(plot=plot)
        return readiness_check.check_readiness(checked_by)





