from django.db.models.signals import post_save
from django.dispatch import receiver
from .models import Booking
from real_estate.dashboard.tasks import publish_domain_event


@receiver(post_save, sender=Booking)
def emit_deal_closed_on_completion(sender, instance: Booking, created: bool, **kwargs):
    if created:
        return
    try:
        if instance.status == "completed":
            publish_domain_event.delay(
                "deal_closed",
                {"booking_id": instance.id, "customer_id": instance.customer_id},
                user_id=None,
                group=f"booking_{instance.id}",
            )
    except Exception:
        pass


