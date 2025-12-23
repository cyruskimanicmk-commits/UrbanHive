import uuid
from rest_framework import viewsets, permissions, status
from rest_framework.decorators import action, api_view, permission_classes
from rest_framework.response import Response
from django.db import transaction
from .models import Customer, Booking, Payment, PaymentPlan, KYCSubmission, Appointment, Contract
from .serializers import (
    CustomerSerializer,
    BookingSerializer,
    PaymentSerializer,
    PaymentPlanSerializer,
    KYCSerializer,
    AppointmentSerializer,
    ContractSerializer,
)
from .mpesa_service import initiate_stk_push, parse_stk_callback, verify_callback_signature
from .notifications import send_sms
from django.conf import settings
from marketing_site.utils import verify_hmac_signature
from real_estate.dashboard.tasks import publish_domain_event
from analytics.event_bus import track_event


class CustomerViewSet(viewsets.ModelViewSet):
    queryset = Customer.objects.all().order_by("-created_at")
    serializer_class = CustomerSerializer
    permission_classes = [permissions.IsAuthenticated]


class PaymentPlanViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = PaymentPlan.objects.all().order_by("months")
    serializer_class = PaymentPlanSerializer
    permission_classes = [permissions.AllowAny]


class BookingViewSet(viewsets.ModelViewSet):
    queryset = (
        Booking.objects.select_related("customer", "parcel", "plan")
        .only(
            "id",
            "booking_reference",
            "customer__id",
            "customer__full_name",
            "customer__phone",
            "parcel__id",
            "parcel__project_id",
            "parcel__parcel_number",
            "price_kes",
            "plan__id",
            "plan__name",
            "status",
            "reserved_at",
        )
        .all()
    )
    serializer_class = BookingSerializer
    # Default: authenticated users for booking management. Public creation via request_booking action below.
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=["post"], permission_classes=[permissions.AllowAny])
    def request_booking(self, request):
        """Public endpoint to request a booking/reservation."""
        customer_data = request.data.get("customer", {})
        booking_data = request.data.get("booking", {})
        if not customer_data or not booking_data:
            return Response({"detail": "customer and booking payloads are required"}, status=status.HTTP_400_BAD_REQUEST)

        with transaction.atomic():
            customer, _ = Customer.objects.get_or_create(
                phone=customer_data.get("phone"),
                defaults={
                    "full_name": customer_data.get("full_name", ""),
                    "email": customer_data.get("email", ""),
                    "national_id": customer_data.get("national_id", ""),
                    "kra_pin": customer_data.get("kra_pin", ""),
                },
            )
            reference = f"BK-{uuid.uuid4().hex[:10].upper()}"
            booking = Booking.objects.create(
                customer=customer,
                parcel_id=booking_data.get("parcel_id"),
                price_kes=booking_data.get("price_kes"),
                plan_id=booking_data.get("plan_id"),
                booking_reference=reference,
                status="pending",
            )
        # Analytics event: escrow initiation is downstream; this is reservation intent
        try:
            track_event(
                "escrow_initiated",
                session_id=request.data.get("session_id"),
                client_user_id=request.data.get("client_user_id"),
                event_properties={
                    "booking_reference": reference,
                    "parcel_id": booking.parcel_id,
                    "amount_kes": booking.price_kes,
                    "form_id": request.data.get("form_id"),
                },
                pii={"phone": customer.phone, "email": customer.email},
            )
        except Exception:
            pass
        # Fire-and-forget SMS (if configured)
        try:
            send_sms(customer.phone, f"Your booking {reference} has been received. We will contact you shortly.")
        except Exception:
            pass
        # Emit domain events
        try:
            publish_domain_event.delay(
                "lead_status_changed",
                {"booking_reference": reference, "status": "pending"},
                user_id=None,
                group=f"parcel_{booking.parcel_id}",
            )
        except Exception:
            pass
        return Response(BookingSerializer(booking).data, status=status.HTTP_201_CREATED)


class PaymentViewSet(viewsets.ModelViewSet):
    queryset = (
        Payment.objects.select_related("booking", "booking__customer", "booking__parcel")
        .only(
            "id",
            "booking__id",
            "booking__booking_reference",
            "booking__customer__full_name",
            "booking__customer__phone",
            "booking__parcel_id",
            "amount_kes",
            "method",
            "mpesa_receipt",
            "paid_at",
        )
        .all()
    )
    serializer_class = PaymentSerializer
    permission_classes = [permissions.IsAuthenticated]

    @action(detail=False, methods=["post"], url_path="mpesa/stk-push", permission_classes=[permissions.IsAuthenticated])
    def mpesa_stk_push(self, request):
        """Scaffold endpoint for initiating an M-Pesa STK Push. Integrate with Daraja here."""
        booking_id = request.data.get("booking_id")
        amount_kes = request.data.get("amount_kes")
        phone = request.data.get("phone")
        if not all([booking_id, amount_kes, phone]):
            return Response({"detail": "booking_id, amount_kes, phone are required"}, status=status.HTTP_400_BAD_REQUEST)
        booking = Booking.objects.get(id=booking_id)
        ref = booking.booking_reference
        try:
            resp = initiate_stk_push(account_reference=ref, amount_kes=int(amount_kes), phone=str(phone))
        except Exception as exc:  # requests or validation error
            return Response({"detail": f"M-Pesa initiation failed: {exc}"}, status=status.HTTP_502_BAD_GATEWAY)
        return Response({"status": "initiated", "provider": "mpesa", "response": resp}, status=status.HTTP_202_ACCEPTED)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def mpesa_callback(request):
    """Receive STK push callback and record Payment when successful."""
    signature = request.headers.get("X-Mpesa-Signature", "") or request.headers.get("X-Safaricom-Signature", "")
    if not verify_callback_signature(request.body, signature):
        return Response({"status": "forbidden", "detail": "invalid signature"}, status=status.HTTP_403_FORBIDDEN)

    parsed = parse_stk_callback(request.data)
    if parsed.get("result_code") != "0":
        return Response({"status": "failed", "detail": parsed.get("result_desc")}, status=status.HTTP_200_OK)
    receipt = parsed.get("mpesa_receipt")
    amount = parsed.get("amount")
    if receipt and Payment.objects.filter(mpesa_receipt=receipt).exists():
        return Response({"status": "duplicate", "receipt": receipt}, status=status.HTTP_200_OK)
    # Link to booking via AccountReference (booking_reference) is not in parsed payload; commonly provided via callback metadata or we store mapping via CheckoutRequestID.
    # For now, accept and store unattached payment note; production impl should map checkout to booking.
    payment = Payment.objects.create(
        booking=Booking.objects.filter(status="pending").order_by("-reserved_at").first(),
        amount_kes=amount or 0,
        method="mpesa",
        mpesa_receipt=receipt or "",
    )
    # Emit event (payment_confirmed)
    try:
        publish_domain_event.delay(
            "payment_confirmed",
            {"booking_id": payment.booking_id, "amount_kes": amount, "receipt": receipt},
            user_id=None,
            group=f"booking_{payment.booking_id}",
        )
    except Exception:
        pass
    return Response({"status": "success", "receipt": receipt}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def reservations(request):
    """Alias for creating a booking via a simple unified endpoint."""
    payload = request.data or {}
    customer_payload = payload.get("customer", {})
    booking_payload = payload.get("booking", {})
    viewset = BookingViewSet.as_view({"post": "request_booking"})
    return viewset(request._request)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def kyc_submit(request):
    serializer = KYCSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    kyc = serializer.save()
    try:
        track_event(
            "kyc_uploaded",
            session_id=request.data.get("session_id"),
            client_user_id=request.data.get("client_user_id"),
            event_properties={
                "customer_id": kyc.customer_id,
                "form_id": request.data.get("form_id"),
            },
        )
    except Exception:
        pass
    return Response(KYCSerializer(kyc).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def create_appointment(request):
    serializer = AppointmentSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    appt = serializer.save()
    try:
        track_event(
            "site_visit_booked",
            session_id=request.data.get("session_id"),
            client_user_id=request.data.get("client_user_id"),
            event_properties={
                "project_id": appt.project_id,
                "parcel_id": appt.parcel_id,
                "scheduled_at": str(appt.scheduled_at),
                "form_id": request.data.get("form_id"),
            },
        )
    except Exception:
        pass
    return Response(AppointmentSerializer(appt).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([permissions.IsAuthenticated])
def create_contract(request):
    serializer = ContractSerializer(data=request.data)
    serializer.is_valid(raise_exception=True)
    contract = serializer.save()
    return Response(ContractSerializer(contract).data, status=status.HTTP_201_CREATED)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def esign_webhook(request):
    # Accept payload and update linked contract status if matching booking/contract info present
    reference = request.data.get("booking_reference")
    status_str = request.data.get("status", "").lower()
    if not reference:
        return Response({"detail": "booking_reference required"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        booking = Booking.objects.get(booking_reference=reference)
        if hasattr(booking, "contract"):
            contract = booking.contract
            contract.status = "signed" if status_str in ("signed", "completed") else contract.status
            contract.save(update_fields=["status", "updated_at"])
    except Booking.DoesNotExist:
        pass
    # Emit event (contract_signed)
    try:
        if reference and status_str:
            publish_domain_event.delay(
                "contract_signed" if status_str in ("signed", "completed") else "contract_updated",
                {"booking_reference": reference, "status": status_str},
                user_id=None,
                group=f"booking_ref_{reference}",
            )
    except Exception:
        pass
    return Response({"status": "ok"}, status=status.HTTP_200_OK)


@api_view(["POST"])
@permission_classes([permissions.AllowAny])
def payments_webhook(request):
    # Generic payment webhook (e.g., escrow, bank). Expect booking_reference and amount.
    sig = request.META.get("HTTP_X_SIGNATURE", "")
    if not verify_hmac_signature(settings.FINANCE_WEBHOOK_SECRET, request.body, sig):
        return Response({"detail": "invalid signature"}, status=status.HTTP_401_UNAUTHORIZED)
    reference = request.data.get("booking_reference")
    amount = request.data.get("amount_kes")
    if not reference or not amount:
        return Response({"detail": "booking_reference and amount_kes are required"}, status=status.HTTP_400_BAD_REQUEST)
    try:
        booking = Booking.objects.get(booking_reference=reference)
        payment = Payment.objects.create(booking=booking, amount_kes=amount, method="bank")
        try:
            publish_domain_event.delay(
                "payment_confirmed",
                {"booking_id": booking.id, "amount_kes": amount, "method": "bank"},
                user_id=None,
                group=f"booking_{booking.id}",
            )
        except Exception:
            pass
        return Response({"status": "recorded"}, status=status.HTTP_201_CREATED)
    except Booking.DoesNotExist:
        return Response({"detail": "booking not found"}, status=status.HTTP_404_NOT_FOUND)


