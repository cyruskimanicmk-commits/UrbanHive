from rest_framework.decorators import api_view, permission_classes
from rest_framework import permissions, status
from rest_framework.response import Response
from .models import Parcel
from django.conf import settings
from marketing_site.utils import verify_hmac_signature
from dashboard.tasks import publish_domain_event


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def parcel_status_changed(request):
    """Webhook to update a parcel's availability status.

    Expected JSON: { "parcel_id": <id>, "availability_status": "available|reserved|sold" }
    """
    # Verify HMAC header
    sig = request.META.get("HTTP_X_SIGNATURE", "")
    if not verify_hmac_signature(settings.OPS_WEBHOOK_SECRET, request.body, sig):
        return Response({"detail": "invalid signature"}, status=status.HTTP_401_UNAUTHORIZED)

    parcel_id = request.data.get("parcel_id")
    status_value = request.data.get("availability_status")
    if not parcel_id or not status_value:
        return Response({"detail": "parcel_id and availability_status are required"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        parcel = Parcel.objects.get(id=parcel_id)
        parcel.availability_status = status_value
        parcel.save(update_fields=["availability_status", "updated_at"])
        try:
            publish_domain_event.delay(
                "parcel_status_changed",
                {"parcel_id": parcel.id, "status": parcel.availability_status},
                user_id=None,
                group=f"parcel_{parcel.id}",
            )
        except Exception:
            pass
        return Response({"status": "ok"}, status=status.HTTP_200_OK)
    except Parcel.DoesNotExist:
        return Response({"detail": "parcel not found"}, status=status.HTTP_404_NOT_FOUND)


