# AFMS Finance - Transaction Ingestion Service
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Transaction ingestion service for processing inbound payments.

Features:
- Idempotent ingestion (prevents duplicates)
- Raw payload preservation with hash integrity
- Connector and processor version tracking
- Reference extraction from narratives
- Event emission for downstream processing
"""

import hashlib
import json
import logging
from decimal import Decimal
from datetime import datetime
from typing import Optional, Dict, Any, List
from dataclasses import dataclass

from django.db import transaction as db_transaction
from django.utils import timezone
from django.core.exceptions import ValidationError

from ..models import InboundTransactionVault, InboundTransactionAudit

logger = logging.getLogger(__name__)


@dataclass
class IngestionResult:
    """Result of transaction ingestion."""
    success: bool
    transaction_id: Optional[str]
    is_duplicate: bool
    error: Optional[str] = None
    raw_payload_hash: Optional[str] = None


@dataclass
class NormalizedTransaction:
    """Normalized transaction data from various providers."""
    provider_code: str
    provider_tx_id: str
    amount: Decimal
    fee_amount: Decimal
    currency: str
    payer_phone: Optional[str]
    payer_name: Optional[str]
    payer_account: Optional[str]
    payment_reference: Optional[str]
    narrative: Optional[str]
    occurred_at: datetime
    settled_at: Optional[datetime]
    raw_payload: Dict[str, Any]
    raw_headers: Optional[Dict[str, Any]]
    provider_batch_id: Optional[str] = None
    county_code: Optional[str] = None
    project_id: Optional[str] = None
    channel: Optional[str] = None


class TransactionIngestionService:
    """
    Service for ingesting inbound payment transactions.
    
    Ensures:
    - Idempotent processing (same transaction never processed twice)
    - Immutable storage (raw payloads preserved with integrity)
    - Full audit trail (all access logged)
    - Version tracking (connector and processor versions)
    """
    
    CONNECTOR_VERSION = '1.0.0'
    PROCESSOR_VERSION = '1.0.0'
    PIPELINE_VERSION = '1.0.0'
    
    def __init__(
        self,
        connector_version: str = None,
        processor_version: str = None
    ):
        """
        Initialize ingestion service.
        
        Args:
            connector_version: Version of the connector used
            processor_version: Version of the processor used
        """
        self.connector_version = connector_version or self.CONNECTOR_VERSION
        self.processor_version = processor_version or self.PROCESSOR_VERSION
    
    @db_transaction.atomic
    def ingest(
        self,
        normalized_tx: NormalizedTransaction,
        idempotency_key: Optional[str] = None
    ) -> IngestionResult:
        """
        Ingest a normalized transaction into the vault.
        
        Args:
            normalized_tx: Normalized transaction data
            idempotency_key: Optional idempotency key (auto-generated if not provided)
            
        Returns:
            IngestionResult with success status and transaction ID
        """
        try:
            # Generate idempotency key if not provided
            if not idempotency_key:
                idempotency_key = f"{normalized_tx.provider_code}:{normalized_tx.provider_tx_id}"
            
            # Check for duplicate (idempotent)
            existing = InboundTransactionVault.objects.filter(
                idempotency_key=idempotency_key
            ).first()
            
            if existing:
                logger.info(f"Duplicate transaction detected: {idempotency_key}")
                return IngestionResult(
                    success=True,
                    transaction_id=str(existing.id),
                    is_duplicate=True,
                    raw_payload_hash=existing.raw_payload_hash
                )
            
            # Calculate raw payload hash
            raw_payload_str = json.dumps(normalized_tx.raw_payload, sort_keys=True)
            raw_payload_hash = hashlib.sha256(raw_payload_str.encode()).hexdigest()
            
            # Hash payer phone for privacy-safe matching
            payer_phone_hash = None
            if normalized_tx.payer_phone:
                payer_phone_hash = hashlib.sha256(
                    normalized_tx.payer_phone.encode()
                ).hexdigest()
            
            # Create transaction record
            tx = InboundTransactionVault.objects.create(
                provider_code=normalized_tx.provider_code,
                provider_tx_id=normalized_tx.provider_tx_id,
                provider_batch_id=normalized_tx.provider_batch_id,
                amount=normalized_tx.amount,
                fee_amount=normalized_tx.fee_amount,
                currency=normalized_tx.currency,
                payer_phone=normalized_tx.payer_phone,
                payer_phone_hash=payer_phone_hash,
                payer_name=normalized_tx.payer_name,
                payer_account=normalized_tx.payer_account,
                payment_reference=normalized_tx.payment_reference,
                narrative=normalized_tx.narrative,
                raw_payload=normalized_tx.raw_payload,
                raw_payload_hash=raw_payload_hash,
                raw_headers=normalized_tx.raw_headers,
                connector_version=self.connector_version,
                processor_version=self.processor_version,
                ingestion_pipeline_version=self.PIPELINE_VERSION,
                occurred_at=normalized_tx.occurred_at,
                settled_at=normalized_tx.settled_at,
                idempotency_key=idempotency_key,
                county_code=normalized_tx.county_code,
                project_id=normalized_tx.project_id,
                channel=normalized_tx.channel or normalized_tx.provider_code
            )
            
            logger.info(f"Transaction ingested: {tx.id}")
            
            return IngestionResult(
                success=True,
                transaction_id=str(tx.id),
                is_duplicate=False,
                raw_payload_hash=raw_payload_hash
            )
            
        except ValidationError as e:
            logger.error(f"Validation error ingesting transaction: {e}")
            return IngestionResult(
                success=False,
                transaction_id=None,
                is_duplicate=False,
                error=str(e)
            )
        except Exception as e:
            logger.exception(f"Error ingesting transaction: {e}")
            return IngestionResult(
                success=False,
                transaction_id=None,
                is_duplicate=False,
                error=str(e)
            )
    
    def ingest_batch(
        self,
        transactions: List[NormalizedTransaction],
        batch_id: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Ingest a batch of transactions.
        
        Args:
            transactions: List of normalized transactions
            batch_id: Optional batch identifier
            
        Returns:
            Statistics dict with counts and results
        """
        stats = {
            'total': len(transactions),
            'success': 0,
            'duplicates': 0,
            'errors': 0,
            'results': []
        }
        
        for tx in transactions:
            if batch_id:
                tx.provider_batch_id = batch_id
            
            result = self.ingest(tx)
            stats['results'].append(result)
            
            if result.success:
                stats['success'] += 1
                if result.is_duplicate:
                    stats['duplicates'] += 1
            else:
                stats['errors'] += 1
        
        return stats
    
    @staticmethod
    def normalize_mpesa_paybill(
        raw_payload: Dict[str, Any],
        raw_headers: Optional[Dict[str, Any]] = None
    ) -> NormalizedTransaction:
        """
        Normalize M-Pesa Paybill callback payload.
        
        Args:
            raw_payload: Raw M-Pesa callback payload
            raw_headers: HTTP headers from callback
            
        Returns:
            NormalizedTransaction
        """
        # Extract from M-Pesa C2B callback format
        body = raw_payload.get('Body', {}).get('stkCallback', raw_payload)
        
        # Handle different M-Pesa formats
        if 'TransID' in raw_payload:
            # C2B format
            return NormalizedTransaction(
                provider_code='mpesa_paybill',
                provider_tx_id=raw_payload.get('TransID'),
                amount=Decimal(str(raw_payload.get('TransAmount', 0))),
                fee_amount=Decimal('0'),
                currency='KES',
                payer_phone=raw_payload.get('MSISDN'),
                payer_name=raw_payload.get('FirstName', '') + ' ' + raw_payload.get('LastName', ''),
                payer_account=raw_payload.get('BillRefNumber'),
                payment_reference=raw_payload.get('BillRefNumber'),
                narrative=raw_payload.get('BillRefNumber'),
                occurred_at=datetime.strptime(
                    raw_payload.get('TransTime', ''),
                    '%Y%m%d%H%M%S'
                ) if raw_payload.get('TransTime') else timezone.now(),
                settled_at=None,
                raw_payload=raw_payload,
                raw_headers=raw_headers,
                channel='mpesa_paybill'
            )
        else:
            # STK Push callback format
            callback_metadata = body.get('CallbackMetadata', {}).get('Item', [])
            metadata = {item['Name']: item.get('Value') for item in callback_metadata}
            
            return NormalizedTransaction(
                provider_code='mpesa',
                provider_tx_id=metadata.get('MpesaReceiptNumber', ''),
                amount=Decimal(str(metadata.get('Amount', 0))),
                fee_amount=Decimal('0'),
                currency='KES',
                payer_phone=metadata.get('PhoneNumber'),
                payer_name=None,
                payer_account=None,
                payment_reference=None,
                narrative=None,
                occurred_at=timezone.now(),
                settled_at=None,
                raw_payload=raw_payload,
                raw_headers=raw_headers,
                channel='mpesa'
            )
    
    @staticmethod
    def normalize_bank_statement(
        row: Dict[str, Any],
        bank_code: str,
        statement_date: datetime
    ) -> NormalizedTransaction:
        """
        Normalize bank statement row.
        
        Args:
            row: Parsed statement row
            bank_code: Bank identifier
            statement_date: Statement date
            
        Returns:
            NormalizedTransaction
        """
        # Generic bank statement format
        return NormalizedTransaction(
            provider_code=bank_code,
            provider_tx_id=row.get('reference', row.get('id', '')),
            amount=Decimal(str(row.get('credit', row.get('amount', 0)))),
            fee_amount=Decimal('0'),
            currency=row.get('currency', 'KES'),
            payer_phone=None,
            payer_name=row.get('payer_name', row.get('description', '')),
            payer_account=row.get('payer_account'),
            payment_reference=row.get('reference'),
            narrative=row.get('narrative', row.get('description', '')),
            occurred_at=row.get('value_date', statement_date),
            settled_at=row.get('value_date'),
            raw_payload=row,
            raw_headers=None,
            provider_batch_id=f"{bank_code}-{statement_date.strftime('%Y%m%d')}",
            channel='bank_import'
        )
    
    @staticmethod
    def normalize_paystack_webhook(
        raw_payload: Dict[str, Any],
        raw_headers: Optional[Dict[str, Any]] = None
    ) -> NormalizedTransaction:
        """
        Normalize Paystack webhook payload.
        
        Args:
            raw_payload: Raw Paystack webhook payload
            raw_headers: HTTP headers from webhook
            
        Returns:
            NormalizedTransaction
        """
        data = raw_payload.get('data', raw_payload)
        
        return NormalizedTransaction(
            provider_code='paystack',
            provider_tx_id=data.get('reference', data.get('id', '')),
            amount=Decimal(str(data.get('amount', 0))) / 100,  # Paystack uses kobo
            fee_amount=Decimal(str(data.get('fees', 0))) / 100,
            currency=data.get('currency', 'KES'),
            payer_phone=data.get('customer', {}).get('phone'),
            payer_name=data.get('customer', {}).get('email'),
            payer_account=None,
            payment_reference=data.get('reference'),
            narrative=data.get('metadata', {}).get('custom_fields', [{}])[0].get('value'),
            occurred_at=datetime.fromisoformat(
                data.get('paid_at', data.get('created_at', '')).replace('Z', '+00:00')
            ) if data.get('paid_at') else timezone.now(),
            settled_at=None,
            raw_payload=raw_payload,
            raw_headers=raw_headers,
            channel='paystack'
        )
    
    def log_access(
        self,
        transaction_id: str,
        action: str,
        user_id: str,
        client_ip: Optional[str] = None,
        user_agent: Optional[str] = None,
        context: Optional[Dict[str, Any]] = None
    ):
        """
        Log access to a transaction (audit trail).
        
        Args:
            transaction_id: Transaction ID accessed
            action: Action performed
            user_id: User performing action
            client_ip: Client IP address
            user_agent: Client user agent
            context: Additional context
        """
        InboundTransactionAudit.objects.create(
            transaction_id=transaction_id,
            action=action,
            performed_by=user_id,
            client_ip=client_ip,
            user_agent=user_agent,
            query_context=context
        )









