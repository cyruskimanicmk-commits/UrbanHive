from rest_framework.routers import DefaultRouter
from django.urls import path
from .views import (
    CustomerViewSet,
    BookingViewSet,
    PaymentViewSet,
    PaymentPlanViewSet,
    mpesa_callback,
    reservations,
    kyc_submit,
    create_appointment,
    create_contract,
    esign_webhook,
    payments_webhook,
)


router = DefaultRouter()
router.register(r"customers", CustomerViewSet, basename="customer")
router.register(r"bookings", BookingViewSet, basename="booking")
router.register(r"payments", PaymentViewSet, basename="payment")
router.register(r"payment-plans", PaymentPlanViewSet, basename="paymentplan")


urlpatterns = router.urls + [
    # Public business endpoints
    path("reservations", reservations, name="reservations"),
    path("kyc", kyc_submit, name="kyc"),
    path("appointments", create_appointment, name="appointments"),
    path("contracts", create_contract, name="contracts"),
    path("payments/webhook", payments_webhook, name="payments-webhook"),
    # M-Pesa callback
    path("payments/mpesa/callback/", mpesa_callback, name="mpesa-callback"),
    # E-sign provider webhook
    path("esign/webhook", esign_webhook, name="esign-webhook"),
]


