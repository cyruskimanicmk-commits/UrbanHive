"""
KRA iTax API Integration Service
For PAYE and AHL filing and payment processing
"""

import requests
import logging
from decimal import Decimal
from datetime import date
from django.conf import settings
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class KRAiTaxService:
    """
    KRA iTax API Integration Service
    
    Note: This is a framework implementation. Actual KRA iTax API endpoints
    and authentication methods should be updated based on official documentation
    from KRA when available.
    """
    
    def __init__(self):
        self.base_url = getattr(settings, 'KRA_ITAX_BASE_URL', 'https://itax.kra.go.ke/api/v1')
        self.api_key = getattr(settings, 'KRA_ITAX_API_KEY', '')
        self.pin = getattr(settings, 'KRA_COMPANY_PIN', '')
        self.session = requests.Session()
        self.session.headers.update({
            'Content-Type': 'application/json',
            'X-API-Key': self.api_key,
        })
    
    def authenticate(self) -> bool:
        """
        Authenticate with KRA iTax API
        Returns True if authentication successful
        """
        try:
            response = self.session.post(
                f'{self.base_url}/auth/login',
                json={
                    'pin': self.pin,
                    'password': settings.KRA_ITAX_PASSWORD
                }
            )
            
            if response.status_code == 200:
                data = response.json()
                self.session.headers.update({
                    'Authorization': f"Bearer {data.get('access_token')}"
                })
                logger.info("KRA iTax authentication successful")
                return True
            else:
                logger.error(f"KRA iTax authentication failed: {response.status_code}")
                return False
                
        except Exception as e:
            logger.error(f"KRA iTax authentication error: {str(e)}")
            return False
    
    def file_paye_return(
        self,
        period_month: int,
        period_year: int,
        employee_returns: List[Dict]
    ) -> Dict:
        """
        File PAYE return (P9A/P10 forms)
        
        Args:
            period_month: Month of return (1-12)
            period_year: Year of return
            employee_returns: List of employee PAYE details
            
        Returns:
            Dict with filing status and reference number
        """
        try:
            payload = {
                'return_type': 'PAYE',
                'period': f"{period_year}-{period_month:02d}",
                'employer_pin': self.pin,
                'employees': employee_returns,
                'total_paye': sum(emp['paye'] for emp in employee_returns),
                'filing_date': date.today().isoformat()
            }
            
            response = self.session.post(
                f'{self.base_url}/returns/paye/file',
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"PAYE return filed successfully: {data.get('reference')}")
                return {
                    'success': True,
                    'reference': data.get('reference'),
                    'filing_date': data.get('filing_date'),
                    'message': 'PAYE return filed successfully'
                }
            else:
                logger.error(f"PAYE filing failed: {response.text}")
                return {
                    'success': False,
                    'error': response.text
                }
                
        except Exception as e:
            logger.error(f"PAYE filing error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def file_ahl_return(
        self,
        period_month: int,
        period_year: int,
        total_employee_levy: Decimal,
        total_employer_levy: Decimal
    ) -> Dict:
        """
        File Affordable Housing Levy return
        
        Args:
            period_month: Month of return
            period_year: Year of return
            total_employee_levy: Total employee AHL
            total_employer_levy: Total employer AHL
            
        Returns:
            Dict with filing status
        """
        try:
            payload = {
                'return_type': 'AHL',
                'period': f"{period_year}-{period_month:02d}",
                'employer_pin': self.pin,
                'employee_levy': float(total_employee_levy),
                'employer_levy': float(total_employer_levy),
                'total_levy': float(total_employee_levy + total_employer_levy),
                'filing_date': date.today().isoformat()
            }
            
            response = self.session.post(
                f'{self.base_url}/returns/ahl/file',
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"AHL return filed successfully: {data.get('reference')}")
                return {
                    'success': True,
                    'reference': data.get('reference'),
                    'filing_date': data.get('filing_date'),
                    'message': 'AHL return filed successfully'
                }
            else:
                logger.error(f"AHL filing failed: {response.text}")
                return {
                    'success': False,
                    'error': response.text
                }
                
        except Exception as e:
            logger.error(f"AHL filing error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def generate_payment_prn(
        self,
        amount: Decimal,
        payment_type: str,  # 'PAYE' or 'AHL'
        period_month: int,
        period_year: int
    ) -> Optional[str]:
        """
        Generate Payment Registration Number (PRN) for iTax payment
        
        Args:
            amount: Payment amount
            payment_type: Type of payment (PAYE or AHL)
            period_month: Period month
            period_year: Period year
            
        Returns:
            PRN string if successful, None otherwise
        """
        try:
            payload = {
                'payment_type': payment_type,
                'amount': float(amount),
                'period': f"{period_year}-{period_month:02d}",
                'taxpayer_pin': self.pin
            }
            
            response = self.session.post(
                f'{self.base_url}/payments/generate-prn',
                json=payload
            )
            
            if response.status_code == 200:
                data = response.json()
                prn = data.get('prn')
                logger.info(f"PRN generated successfully: {prn}")
                return prn
            else:
                logger.error(f"PRN generation failed: {response.text}")
                return None
                
        except Exception as e:
            logger.error(f"PRN generation error: {str(e)}")
            return None
    
    def check_payment_status(self, prn: str) -> Dict:
        """
        Check payment status using PRN
        
        Args:
            prn: Payment Registration Number
            
        Returns:
            Dict with payment status
        """
        try:
            response = self.session.get(
                f'{self.base_url}/payments/status/{prn}'
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    'success': True,
                    'status': data.get('status'),
                    'amount_paid': data.get('amount_paid'),
                    'payment_date': data.get('payment_date'),
                    'receipt_number': data.get('receipt_number')
                }
            else:
                return {
                    'success': False,
                    'error': response.text
                }
                
        except Exception as e:
            logger.error(f"Payment status check error: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }
    
    def download_payment_receipt(self, receipt_number: str) -> Optional[bytes]:
        """
        Download payment receipt PDF
        
        Args:
            receipt_number: KRA receipt number
            
        Returns:
            PDF bytes if successful, None otherwise
        """
        try:
            response = self.session.get(
                f'{self.base_url}/receipts/download/{receipt_number}',
                stream=True
            )
            
            if response.status_code == 200:
                return response.content
            else:
                logger.error(f"Receipt download failed: {response.status_code}")
                return None
                
        except Exception as e:
            logger.error(f"Receipt download error: {str(e)}")
            return None


# Usage Example:
"""
from core.services.kra_itax_integration import KRAiTaxService

# Initialize service
kra = KRAiTaxService()

# Authenticate
if kra.authenticate():
    # File PAYE return
    employee_returns = [
        {
            'employee_pin': 'A123456789X',
            'employee_name': 'John Kamau',
            'gross_pay': 100000,
            'paye': 22383.35,
            'nssf': 2160,
            'shif': 2750
        }
    ]
    
    result = kra.file_paye_return(
        period_month=12,
        period_year=2024,
        employee_returns=employee_returns
    )
    
    if result['success']:
        print(f"Filed successfully: {result['reference']}")
        
        # Generate PRN for payment
        prn = kra.generate_payment_prn(
            amount=Decimal('22383.35'),
            payment_type='PAYE',
            period_month=12,
            period_year=2024
        )
        
        print(f"PRN: {prn}")
"""





