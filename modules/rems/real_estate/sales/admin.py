from django.contrib import admin
from .models import Customer, Booking, Payment, PaymentPlan


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = ("full_name", "phone", "email", "national_id", "kra_pin", "created_at")
    search_fields = ("full_name", "phone", "email", "national_id", "kra_pin")


@admin.register(PaymentPlan)
class PaymentPlanAdmin(admin.ModelAdmin):
    list_display = ("name", "deposit_percent", "months")


@admin.register(Booking)
class BookingAdmin(admin.ModelAdmin):
    list_display = ("booking_reference", "customer", "parcel", "price_kes", "status", "reserved_at")
    list_filter = ("status",)
    search_fields = ("booking_reference", "customer__full_name", "parcel__parcel_number")


@admin.register(Payment)
class PaymentAdmin(admin.ModelAdmin):
    list_display = ("booking", "amount_kes", "method", "mpesa_receipt", "paid_at")
    list_filter = ("method",)


