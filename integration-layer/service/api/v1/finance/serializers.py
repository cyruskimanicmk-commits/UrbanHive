"""Serializers for finance command proxy endpoints."""
from __future__ import annotations

from typing import Dict

from rest_framework import serializers


class CreateDealAccountSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    listing_id = serializers.UUIDField()
    plot_id = serializers.UUIDField()
    customer_id = serializers.UUIDField()
    currency = serializers.CharField(max_length=10)
    pricing_template_id = serializers.UUIDField()
    document_pack_id = serializers.UUIDField()
    metadata = serializers.DictField(required=False, default=dict)


class RequestPaymentScheduleSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    payment_schedule_template_id = serializers.UUIDField(required=False, allow_null=True)
    custom_terms = serializers.DictField(required=False)
    deposit_percent = serializers.DecimalField(max_digits=5, decimal_places=2, required=False)
    installment_plan = serializers.DictField(required=False)


class RequestDepositReceiptingSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    payment_intent_id = serializers.UUIDField()
    evidence_document_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)
    expected_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    value_date = serializers.DateField()


class SubmitPaymentClaimSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    schedule_line_id = serializers.UUIDField()
    requested_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    claim_reason = serializers.CharField(max_length=255)
    evidence_document_ids = serializers.ListField(child=serializers.UUIDField(), required=False)


class RequestRescheduleSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    current_schedule_version = serializers.IntegerField(min_value=1)
    proposed_plan = serializers.DictField()
    justification = serializers.CharField(max_length=1000)
    approval_chain = serializers.ListField(child=serializers.CharField(), allow_empty=False)


class RequestRefundSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    receipt_id = serializers.UUIDField(required=False, allow_null=True)
    credit_note_id = serializers.UUIDField(required=False, allow_null=True)
    refund_reason_code = serializers.CharField(max_length=100)
    requested_amount = serializers.DecimalField(max_digits=12, decimal_places=2)
    destination_account = serializers.CharField(max_length=255)

    def validate(self, attrs: Dict) -> Dict:
        if not attrs.get("receipt_id") and not attrs.get("credit_note_id"):
            raise serializers.ValidationError("One of receipt_id or credit_note_id is required")
        return attrs


class RequestWriteOffSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    invoice_id = serializers.UUIDField(required=False, allow_null=True)
    schedule_line_id = serializers.UUIDField(required=False, allow_null=True)
    reason_code = serializers.CharField(max_length=100)
    evidence_id = serializers.UUIDField()

    def validate(self, attrs: Dict) -> Dict:
        if not attrs.get("invoice_id") and not attrs.get("schedule_line_id"):
            raise serializers.ValidationError("invoice_id or schedule_line_id must be supplied")
        return attrs


class RequestCommissionCalculationSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    listing_id = serializers.UUIDField()
    sales_agent_ids = serializers.ListField(child=serializers.UUIDField(), allow_empty=False)
    split_rules = serializers.DictField()
    commission_plan_id = serializers.UUIDField()


class RequestTransferFinanceCheckSerializer(serializers.Serializer):
    deal_id = serializers.UUIDField()
    plot_id = serializers.UUIDField()
    document_pack_id = serializers.UUIDField()
    cleared_amount = serializers.DecimalField(max_digits=12, decimal_places=2, required=False)
