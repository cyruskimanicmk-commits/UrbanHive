# Integration Layer - Base Payment Gateway Adapter
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Base classes for payment gateway adapters.

All payment provider adapters must implement this interface
to ensure consistent behavior across the system.
"""

from abc import ABC, abstractmethod
from decimal import Decimal
from datetime import datetime
from typing import Optional, Dict, Any, Tuple, List
from dataclasses import dataclass, field


@dataclass
class AdapterConfig:
    """Base configuration for adapters."""
    pass


@dataclass
class PaymentIntent:
    """Payment intent/request."""
    intent_id: str
    provider_code: str
    provider_intent_id: str
    amount: Decimal
    currency: str
    status: str  # pending, completed, failed, cancelled
    customer_reference: str
    schedule_line_id: Optional[str] = None
    deal_id: Optional[str] = None
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class WebhookValidation:
    """Result of webhook validation."""
    valid: bool
    error: Optional[str] = None
    signature_verified: bool = False
    timestamp_verified: bool = False


@dataclass
class NormalizedTransaction:
    """Normalized transaction from any provider."""
    provider_code: str
    provider_tx_id: str
    amount: Decimal
    fee_amount: Decimal
    net_amount: Decimal
    currency: str
    payer_phone: Optional[str]
    payer_name: Optional[str]
    payer_account: Optional[str]
    payment_reference: Optional[str]
    narrative: Optional[str]
    status: str  # pending, completed, failed
    occurred_at: datetime
    settled_at: Optional[datetime]
    raw_payload: Dict[str, Any]
    provider_batch_id: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class SettlementBatch:
    """Settlement batch from provider."""
    batch_id: str
    provider_code: str
    period_start: datetime
    period_end: datetime
    total_gross: Decimal
    total_fees: Decimal
    total_net: Decimal
    currency: str
    transaction_count: int
    file_reference: Optional[str]
    raw_payload: Dict[str, Any]


class PaymentGatewayAdapter(ABC):
    """
    Abstract base class for payment gateway adapters.
    
    All payment provider integrations must implement this interface.
    """
    
    # Provider identification
    PROVIDER_CODE: str = ''
    PROVIDER_NAME: str = ''
    
    # Feature flags
    FEATURES: Dict[str, bool] = {
        'collections': False,
        'payouts': False,
        'refunds': False,
        'push_prompt': False,
        'mobile_money': False,
        'card': False,
        'bank_transfer': False,
    }
    
    # ========================================
    # Payment Operations
    # ========================================
    
    @abstractmethod
    def create_payment_request(
        self,
        amount: Decimal,
        phone_number: str,
        reference: str,
        description: str = ''
    ) -> PaymentIntent:
        """
        Create a payment request/intent.
        
        Args:
            amount: Payment amount
            phone_number: Customer phone/identifier
            reference: Payment reference
            description: Transaction description
            
        Returns:
            PaymentIntent with provider-specific IDs
        """
        pass
    
    def initiate_push_prompt(
        self,
        amount: Decimal,
        phone_number: str,
        reference: str,
        description: str = ''
    ) -> PaymentIntent:
        """
        Initiate STK Push or USSD prompt if supported.
        
        Default implementation calls create_payment_request.
        Override for providers with specific push implementations.
        """
        if not self.FEATURES.get('push_prompt'):
            raise NotImplementedError(
                f"{self.PROVIDER_NAME} does not support push prompts"
            )
        return self.create_payment_request(amount, phone_number, reference, description)
    
    @abstractmethod
    def verify_payment_status(
        self,
        provider_payment_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Verify payment status with provider.
        
        Args:
            provider_payment_id: Provider's payment/transaction ID
            metadata: Optional additional context
            
        Returns:
            Status information dict
        """
        pass
    
    # ========================================
    # Webhook Handling
    # ========================================
    
    @abstractmethod
    def validate_webhook(
        self,
        headers: Dict[str, str],
        body: bytes
    ) -> WebhookValidation:
        """
        Validate incoming webhook signature and payload.
        
        Args:
            headers: HTTP request headers
            body: Raw request body
            
        Returns:
            WebhookValidation result
        """
        pass
    
    @abstractmethod
    def parse_webhook(
        self,
        body: bytes
    ) -> Dict[str, Any]:
        """
        Parse webhook payload into normalized format.
        
        Args:
            body: Raw webhook body
            
        Returns:
            Normalized transaction data dict
        """
        pass
    
    # ========================================
    # Transaction Queries
    # ========================================
    
    @abstractmethod
    def fetch_transactions(
        self,
        start_date: datetime,
        end_date: datetime,
        cursor: Optional[str] = None
    ) -> Tuple[List[NormalizedTransaction], Optional[str]]:
        """
        Fetch transactions for a date range.
        
        Args:
            start_date: Start of date range
            end_date: End of date range
            cursor: Pagination cursor
            
        Returns:
            Tuple of (transactions list, next cursor)
        """
        pass
    
    @abstractmethod
    def fetch_settlement_batches(
        self,
        start_date: datetime,
        end_date: datetime,
        cursor: Optional[str] = None
    ) -> Tuple[List[SettlementBatch], Optional[str]]:
        """
        Fetch settlement batches for a date range.
        
        Args:
            start_date: Start of date range
            end_date: End of date range
            cursor: Pagination cursor
            
        Returns:
            Tuple of (batches list, next cursor)
        """
        pass
    
    # ========================================
    # Fee Calculation
    # ========================================
    
    @abstractmethod
    def calculate_fees(
        self,
        tx_payload: Dict[str, Any]
    ) -> Dict[str, Decimal]:
        """
        Calculate fees for a transaction.
        
        Args:
            tx_payload: Transaction data
            
        Returns:
            Dict with fee_amount and net_amount
        """
        pass
    
    # ========================================
    # Refunds (if supported)
    # ========================================
    
    def request_refund(
        self,
        original_tx_id: str,
        amount: Decimal,
        reason: str
    ) -> Dict[str, Any]:
        """
        Request refund for a transaction.
        
        Args:
            original_tx_id: Original transaction ID
            amount: Refund amount
            reason: Refund reason
            
        Returns:
            Refund request result
        """
        if not self.FEATURES.get('refunds'):
            raise NotImplementedError(
                f"{self.PROVIDER_NAME} does not support refunds via API"
            )
        raise NotImplementedError("Subclass must implement request_refund")
    
    # ========================================
    # Health Check
    # ========================================
    
    def health_check(self) -> Dict[str, Any]:
        """
        Check adapter health/connectivity.
        
        Returns:
            Health status dict
        """
        return {
            'provider_code': self.PROVIDER_CODE,
            'provider_name': self.PROVIDER_NAME,
            'status': 'unknown',
            'message': 'Health check not implemented'
        }


class StatementImportAdapter(ABC):
    """
    Base class for bank statement import adapters.
    
    Used for importing transactions from bank statement files
    (CSV, Excel, PDF, etc.)
    """
    
    PROVIDER_CODE: str = ''
    SUPPORTED_FORMATS: List[str] = []
    
    @abstractmethod
    def parse_statement(
        self,
        file_content: bytes,
        file_format: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> List[NormalizedTransaction]:
        """
        Parse bank statement file into transactions.
        
        Args:
            file_content: Raw file content
            file_format: File format (csv, xlsx, pdf)
            metadata: Optional parsing hints
            
        Returns:
            List of normalized transactions
        """
        pass
    
    @abstractmethod
    def detect_format(
        self,
        file_content: bytes,
        filename: str
    ) -> Optional[str]:
        """
        Detect file format from content/filename.
        
        Args:
            file_content: Raw file content
            filename: Original filename
            
        Returns:
            Detected format or None
        """
        pass
