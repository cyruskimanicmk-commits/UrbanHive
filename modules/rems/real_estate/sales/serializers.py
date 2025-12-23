from rest_framework import serializers
from .models import Customer, Booking, Payment, PaymentPlan, KYCSubmission, Appointment, Contract


class CustomerSerializer(serializers.ModelSerializer):
    class Meta:
        model = Customer
        fields = [
            "id",
            "full_name",
            "email",
            "phone",
            "national_id",
            "kra_pin",
            "consent_marketing",
            "consent_contact",
            "consent_sms",
            "created_at",
        ]


class PaymentPlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = PaymentPlan
        fields = ["id", "name", "deposit_percent", "months", "description"]


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = [
            "id",
            "booking_reference",
            "customer",
            "parcel",
            "price_kes",
            "plan",
            "status",
            "reserved_at",
        ]


class PaymentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Payment
        fields = ["id", "booking", "amount_kes", "method", "mpesa_receipt", "paid_at"]


class KYCSerializer(serializers.ModelSerializer):
    national_id = serializers.CharField(write_only=True)
    kra_pin = serializers.CharField(write_only=True, required=False, allow_blank=True)

    class Meta:
        model = KYCSubmission
        fields = [
            "id",
            "customer",
            "full_name",
            "national_id",
            "kra_pin",
            "email",
            "phone",
            "data",
            "created_at",
        ]
        read_only_fields = ["created_at"]

    def create(self, validated_data):
        import hashlib
        national_id = validated_data.pop("national_id", "")
        kra_pin = validated_data.pop("kra_pin", "")
        validated_data["national_id_hash"] = hashlib.sha256(national_id.encode()).hexdigest() if national_id else ""
        validated_data["kra_pin_hash"] = hashlib.sha256(kra_pin.encode()).hexdigest() if kra_pin else ""
        return super().create(validated_data)


class AppointmentSerializer(serializers.ModelSerializer):
    class Meta:
        model = Appointment
        fields = ["id", "customer", "project", "parcel", "scheduled_at", "notes", "created_at"]


class ContractSerializer(serializers.ModelSerializer):
    class Meta:
        model = Contract
        fields = ["id", "booking", "status", "document_url", "created_at", "updated_at"]


