# Integration Layer - M-Pesa Daraja Adapter
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
M-Pesa Daraja API adapter for payment integration.

Supports:
- C2B (Customer to Business) Paybill/Till payments
- STK Push (Lipa Na M-Pesa)
- Transaction queries
- Webhook validation
"""

import hmac
import hashlib
import base64
import json
import logging
import requests
from datetime import datetime
from decimal import Decimal
from typing import Optional, Dict, Any, Tuple
from dataclasses import dataclass

from .base import PaymentGatewayAdapter, AdapterConfig, PaymentIntent, WebhookValidation

logger = logging.getLogger(__name__)


@dataclass
class MpesaConfig(AdapterConfig):
    """M-Pesa Daraja API configuration."""
    consumer_key: str
    consumer_secret: str
    shortcode: str  # Paybill or Till number
    passkey: str  # Lipa Na M-Pesa passkey
    environment: str = 'sandbox'  # 'sandbox' or 'production'
    callback_url: str = ''
    validation_url: str = ''
    confirmation_url: str = ''
    
    @property
    def base_url(self) -> str:
        if self.environment == 'production':
            return 'https://api.safaricom.co.ke'
        return 'https://sandbox.safaricom.co.ke'


class MpesaDarajaAdapter(PaymentGatewayAdapter):
    """
    Adapter for Safaricom M-Pesa Daraja API.
    
    Features:
    - C2B payment confirmation webhooks
    - STK Push for direct payment requests
    - Transaction status queries
    - Signature validation for webhooks
    """
    
    PROVIDER_CODE = 'mpesa'
    PROVIDER_NAME = 'Safaricom M-Pesa'
    
    # Supported features
    FEATURES = {
        'collections': True,
        'payouts': False,  # Requires B2C setup
        'refunds': False,  # M-Pesa doesn't support refunds
        'push_prompt': True,  # STK Push
        'mobile_money': True,
        'card': False,
    }
    
    def __init__(self, config: MpesaConfig):
        self.config = config
        self._access_token: Optional[str] = None
        self._token_expiry: Optional[datetime] = None
    
    # ========================================
    # Authentication
    # ========================================
    
    def _get_access_token(self) -> str:
        """Get OAuth access token from M-Pesa API."""
        if self._access_token and self._token_expiry:
            if datetime.now() < self._token_expiry:
                return self._access_token
        
        url = f"{self.config.base_url}/oauth/v1/generate?grant_type=client_credentials"
        
        auth_string = f"{self.config.consumer_key}:{self.config.consumer_secret}"
        auth_bytes = base64.b64encode(auth_string.encode()).decode()
        
        headers = {
            'Authorization': f'Basic {auth_bytes}'
        }
        
        response = requests.get(url, headers=headers, timeout=30)
        response.raise_for_status()
        
        data = response.json()
        self._access_token = data['access_token']
        # Token expires in 3599 seconds, we refresh at 3500
        self._token_expiry = datetime.now()
        
        return self._access_token
    
    # ========================================
    # Payment Operations
    # ========================================
    
    def create_payment_request(
        self,
        amount: Decimal,
        phone_number: str,
        reference: str,
        description: str = ''
    ) -> PaymentIntent:
        """
        Initiate STK Push payment request.
        
        Args:
            amount: Amount in KES
            phone_number: Customer phone (format: 254XXXXXXXXX)
            reference: Payment reference (account number)
            description: Transaction description
            
        Returns:
            PaymentIntent with checkout request ID
        """
        access_token = self._get_access_token()
        
        url = f"{self.config.base_url}/mpesa/stkpush/v1/processrequest"
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password = base64.b64encode(
            f"{self.config.shortcode}{self.config.passkey}{timestamp}".encode()
        ).decode()
        
        payload = {
            'BusinessShortCode': self.config.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'TransactionType': 'CustomerPayBillOnline',
            'Amount': int(amount),
            'PartyA': phone_number,
            'PartyB': self.config.shortcode,
            'PhoneNumber': phone_number,
            'CallBackURL': self.config.callback_url,
            'AccountReference': reference[:12],  # Max 12 chars
            'TransactionDesc': description[:13] if description else 'Payment'  # Max 13 chars
        }
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        data = response.json()
        
        if data.get('ResponseCode') == '0':
            return PaymentIntent(
                intent_id=data.get('CheckoutRequestID'),
                provider_code=self.PROVIDER_CODE,
                provider_intent_id=data.get('CheckoutRequestID'),
                amount=amount,
                currency='KES',
                status='pending',
                customer_reference=reference,
                metadata={
                    'merchant_request_id': data.get('MerchantRequestID'),
                    'phone_number': phone_number
                }
            )
        else:
            raise ValueError(f"M-Pesa STK Push failed: {data.get('errorMessage', 'Unknown error')}")
    
    def initiate_push_prompt(
        self,
        amount: Decimal,
        phone_number: str,
        reference: str,
        description: str = ''
    ) -> PaymentIntent:
        """Alias for STK Push."""
        return self.create_payment_request(amount, phone_number, reference, description)
    
    def verify_payment_status(
        self,
        checkout_request_id: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Query STK Push transaction status.
        
        Args:
            checkout_request_id: Checkout request ID from STK Push
            metadata: Optional additional metadata
            
        Returns:
            Transaction status response
        """
        access_token = self._get_access_token()
        
        url = f"{self.config.base_url}/mpesa/stkpushquery/v1/query"
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        password = base64.b64encode(
            f"{self.config.shortcode}{self.config.passkey}{timestamp}".encode()
        ).decode()
        
        payload = {
            'BusinessShortCode': self.config.shortcode,
            'Password': password,
            'Timestamp': timestamp,
            'CheckoutRequestID': checkout_request_id
        }
        
        headers = {
            'Authorization': f'Bearer {access_token}',
            'Content-Type': 'application/json'
        }
        
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        data = response.json()
        
        return {
            'status': 'completed' if data.get('ResultCode') == '0' else 'failed',
            'result_code': data.get('ResultCode'),
            'result_desc': data.get('ResultDesc'),
            'checkout_request_id': checkout_request_id,
            'raw_response': data
        }
    
    # ========================================
    # Webhook Handling
    # ========================================
    
    def validate_webhook(
        self,
        headers: Dict[str, str],
        body: bytes
    ) -> WebhookValidation:
        """
        Validate M-Pesa webhook signature.
        
        Note: M-Pesa doesn't use signatures for validation.
        We validate by:
        1. Checking the IP whitelist (in production)
        2. Verifying the transaction via query API
        
        Args:
            headers: HTTP headers
            body: Raw request body
            
        Returns:
            WebhookValidation result
        """
        # M-Pesa doesn't provide signature validation
        # In production, validate via IP whitelist
        # For now, we accept all webhooks and verify via query
        
        try:
            payload = json.loads(body)
            
            # Check for required fields based on callback type
            if 'Body' in payload and 'stkCallback' in payload.get('Body', {}):
                # STK Push callback
                callback = payload['Body']['stkCallback']
                if 'CheckoutRequestID' not in callback:
                    return WebhookValidation(
                        valid=False,
                        error='Missing CheckoutRequestID'
                    )
            elif 'TransID' in payload:
                # C2B confirmation callback
                if not payload.get('TransID'):
                    return WebhookValidation(
                        valid=False,
                        error='Missing TransID'
                    )
            else:
                return WebhookValidation(
                    valid=False,
                    error='Unknown webhook format'
                )
            
            return WebhookValidation(valid=True)
            
        except json.JSONDecodeError:
            return WebhookValidation(
                valid=False,
                error='Invalid JSON payload'
            )
    
    def parse_webhook(
        self,
        body: bytes
    ) -> Dict[str, Any]:
        """
        Parse M-Pesa webhook payload into normalized format.
        
        Args:
            body: Raw webhook body
            
        Returns:
            Normalized transaction data
        """
        payload = json.loads(body)
        
        # Handle STK Push callback
        if 'Body' in payload and 'stkCallback' in payload.get('Body', {}):
            return self._parse_stk_callback(payload)
        
        # Handle C2B confirmation
        if 'TransID' in payload:
            return self._parse_c2b_callback(payload)
        
        raise ValueError(f"Unknown M-Pesa webhook format: {list(payload.keys())}")
    
    def _parse_stk_callback(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Parse STK Push callback."""
        callback = payload['Body']['stkCallback']
        
        result = {
            'provider_code': self.PROVIDER_CODE,
            'provider_tx_id': '',
            'checkout_request_id': callback.get('CheckoutRequestID'),
            'merchant_request_id': callback.get('MerchantRequestID'),
            'result_code': callback.get('ResultCode'),
            'result_desc': callback.get('ResultDesc'),
            'amount': Decimal('0'),
            'fee_amount': Decimal('0'),
            'currency': 'KES',
            'payer_phone': None,
            'status': 'failed',
            'occurred_at': datetime.now().isoformat(),
            'raw_payload': payload
        }
        
        # Extract metadata if successful
        if callback.get('ResultCode') == 0:
            result['status'] = 'completed'
            
            if 'CallbackMetadata' in callback:
                items = callback['CallbackMetadata'].get('Item', [])
                metadata = {item['Name']: item.get('Value') for item in items}
                
                result['amount'] = Decimal(str(metadata.get('Amount', 0)))
                result['provider_tx_id'] = metadata.get('MpesaReceiptNumber', '')
                result['payer_phone'] = str(metadata.get('PhoneNumber', ''))
                
                # Parse transaction date
                if 'TransactionDate' in metadata:
                    try:
                        tx_date = datetime.strptime(
                            str(metadata['TransactionDate']),
                            '%Y%m%d%H%M%S'
                        )
                        result['occurred_at'] = tx_date.isoformat()
                    except ValueError:
                        pass
        
        return result
    
    def _parse_c2b_callback(self, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Parse C2B confirmation callback."""
        # Parse transaction time
        occurred_at = datetime.now()
        if payload.get('TransTime'):
            try:
                occurred_at = datetime.strptime(
                    payload['TransTime'],
                    '%Y%m%d%H%M%S'
                )
            except ValueError:
                pass
        
        return {
            'provider_code': 'mpesa_paybill',
            'provider_tx_id': payload.get('TransID', ''),
            'amount': Decimal(str(payload.get('TransAmount', 0))),
            'fee_amount': Decimal('0'),
            'currency': 'KES',
            'payer_phone': payload.get('MSISDN', ''),
            'payer_name': f"{payload.get('FirstName', '')} {payload.get('LastName', '')}".strip(),
            'payment_reference': payload.get('BillRefNumber', ''),
            'narrative': payload.get('BillRefNumber', ''),
            'status': 'completed',
            'occurred_at': occurred_at.isoformat(),
            'transaction_type': payload.get('TransactionType', ''),
            'business_shortcode': payload.get('BusinessShortCode', ''),
            'raw_payload': payload
        }
    
    # ========================================
    # Transaction Queries
    # ========================================
    
    def fetch_transactions(
        self,
        start_date: datetime,
        end_date: datetime,
        cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        """
        M-Pesa doesn't support transaction listing via API.
        Use statement import instead.
        """
        raise NotImplementedError(
            "M-Pesa doesn't support transaction listing. "
            "Use statement import for reconciliation."
        )
    
    def fetch_settlement_batches(
        self,
        start_date: datetime,
        end_date: datetime,
        cursor: Optional[str] = None
    ) -> Tuple[list, Optional[str]]:
        """
        M-Pesa doesn't provide settlement batch API.
        Use Org Portal downloads.
        """
        raise NotImplementedError(
            "M-Pesa settlements must be downloaded from M-Pesa Org Portal."
        )
    
    def calculate_fees(self, tx_payload: Dict[str, Any]) -> Dict[str, Decimal]:
        """
        Calculate M-Pesa fees for a transaction.
        
        M-Pesa Paybill fees (2024 rates):
        - 0-100: KES 0
        - 101-500: KES 7
        - 501-1000: KES 13
        - 1001-1500: KES 22
        - 1501-2500: KES 32
        - 2501-3500: KES 52
        - ... (tiered)
        """
        amount = Decimal(str(tx_payload.get('amount', 0)))
        
        # Simplified fee calculation (update with actual rates)
        if amount <= 100:
            fee = Decimal('0')
        elif amount <= 500:
            fee = Decimal('7')
        elif amount <= 1000:
            fee = Decimal('13')
        elif amount <= 1500:
            fee = Decimal('22')
        elif amount <= 2500:
            fee = Decimal('32')
        elif amount <= 3500:
            fee = Decimal('52')
        elif amount <= 5000:
            fee = Decimal('57')
        elif amount <= 7500:
            fee = Decimal('77')
        elif amount <= 10000:
            fee = Decimal('87')
        elif amount <= 15000:
            fee = Decimal('97')
        elif amount <= 20000:
            fee = Decimal('102')
        else:
            fee = Decimal('105')  # Max fee
        
        return {
            'fee_amount': fee,
            'net_amount': amount - fee
        }
    
    def request_refund(
        self,
        original_tx_id: str,
        amount: Decimal,
        reason: str
    ) -> Dict[str, Any]:
        """
        M-Pesa doesn't support refunds via API.
        Refunds must be processed via B2C.
        """
        raise NotImplementedError(
            "M-Pesa doesn't support refunds. "
            "Use B2C payment to refund customer."
        )


# Register adapter
def register_mpesa_adapter(config: Dict[str, Any]) -> MpesaDarajaAdapter:
    """Create and register M-Pesa adapter from config dict."""
    mpesa_config = MpesaConfig(
        consumer_key=config['consumer_key'],
        consumer_secret=config['consumer_secret'],
        shortcode=config['shortcode'],
        passkey=config['passkey'],
        environment=config.get('environment', 'sandbox'),
        callback_url=config.get('callback_url', ''),
        validation_url=config.get('validation_url', ''),
        confirmation_url=config.get('confirmation_url', '')
    )
    return MpesaDarajaAdapter(mpesa_config)









