"""
Django signals for core business logic models.
"""
from django.db.models.signals import post_save, pre_save
from django.dispatch import receiver
import logging

logger = logging.getLogger(__name__)


@receiver(pre_save, sender="core.Plot")
def inherit_plot_status(sender, instance, **kwargs):
    """Auto-inherit status from parent Parcel/Project when plot is saved."""
    if instance.pk is None or not instance.legal_status or instance.legal_status == "pending":
        instance.inherit_status_from_parents()


@receiver(post_save, sender="core.Reservation")
def create_payment_schedule(sender, instance, created, **kwargs):
    """Auto-create payment schedule when reservation is created."""
    if created and not instance.payment_schedule_created:
        instance.create_payment_schedule()


@receiver(post_save, sender="core.AcquisitionCost")
def post_acquisition_cost_to_ledger(sender, instance, created, **kwargs):
    """Auto-post acquisition cost to cost ledger when parcel is set."""
    if created and instance.parcel and not instance.posted_to_ledger:
        try:
            instance.post_to_ledger(instance.created_by)
        except Exception as e:
            logger.error(f"Error posting acquisition cost to ledger: {e}")





