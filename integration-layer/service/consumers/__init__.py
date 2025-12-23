"""Integration event consumers registry."""
from .search_consumer import handle_listing_visibility_changed
from .finance_consumers import (
    handle_schedule_activated,
    handle_cleared_deposit,
    handle_cleared_threshold,
    handle_cleared_final,
    handle_match_confirmed,
    handle_cleared_payment_confirmed,
    handle_inbound_transaction_ingested,
)
from .event_gateway_consumers import handle_event_gateway_received

CONSUMER_REGISTRY = {
    "ListingVisibilityChanged": handle_listing_visibility_changed,
    "ScheduleActivated": handle_schedule_activated,
    "ClearedDeposit": handle_cleared_deposit,
    "ClearedThreshold": handle_cleared_threshold,
    "ClearedFinal": handle_cleared_final,
    "MatchConfirmed": handle_match_confirmed,
    "ClearedPaymentConfirmed": handle_cleared_payment_confirmed,
    "InboundTransactionIngested": handle_inbound_transaction_ingested,
    "event_gateway.received": handle_event_gateway_received,
}

__all__ = [
    "CONSUMER_REGISTRY",
    "handle_listing_visibility_changed",
    "handle_schedule_activated",
    "handle_cleared_deposit",
    "handle_cleared_threshold",
    "handle_cleared_final",
    "handle_match_confirmed",
    "handle_cleared_payment_confirmed",
    "handle_inbound_transaction_ingested",
    "handle_event_gateway_received",
]
