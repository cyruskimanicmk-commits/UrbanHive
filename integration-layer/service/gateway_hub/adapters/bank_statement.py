# Integration Layer - Bank Statement Import Adapter
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Bank statement import adapter for reconciliation.

Supports:
- CSV bank statement parsing
- Excel (XLSX) statement parsing
- Multiple Kenya bank formats (KCB, Equity, Coop, etc.)
"""

import csv
import io
import re
import logging
from decimal import Decimal, InvalidOperation
from datetime import datetime
from typing import Optional, Dict, Any, List

from .base import StatementImportAdapter, NormalizedTransaction

logger = logging.getLogger(__name__)


class KenyaBankStatementAdapter(StatementImportAdapter):
    """
    Adapter for importing Kenya bank statements.
    
    Supports CSV and Excel formats from major banks:
    - KCB Bank
    - Equity Bank
    - Cooperative Bank
    - NCBA
    - Stanbic
    - DTB
    - Absa Kenya
    """
    
    PROVIDER_CODE = 'bank_import'
    SUPPORTED_FORMATS = ['csv', 'xlsx', 'xls']
    
    # Bank-specific column mappings
    BANK_MAPPINGS = {
        'kcb': {
            'date': ['transaction date', 'date', 'value date'],
            'description': ['description', 'narrative', 'particulars'],
            'reference': ['reference', 'ref', 'cheque no'],
            'credit': ['credit', 'cr', 'credit amount', 'deposits'],
            'debit': ['debit', 'dr', 'debit amount', 'withdrawals'],
            'balance': ['balance', 'running balance'],
        },
        'equity': {
            'date': ['date', 'transaction date', 'value date'],
            'description': ['description', 'narrative', 'transaction details'],
            'reference': ['reference', 'ref no', 'transaction ref'],
            'credit': ['credit', 'cr amount', 'deposit'],
            'debit': ['debit', 'dr amount', 'withdrawal'],
            'balance': ['balance', 'available balance'],
        },
        'coop': {
            'date': ['date', 'trans date', 'value date'],
            'description': ['particulars', 'description', 'narrative'],
            'reference': ['reference', 'cheque no', 'trans ref'],
            'credit': ['credit', 'cr', 'receipts'],
            'debit': ['debit', 'dr', 'payments'],
            'balance': ['balance'],
        },
        'generic': {
            'date': ['date', 'transaction date', 'value date', 'posting date'],
            'description': ['description', 'narrative', 'particulars', 'details'],
            'reference': ['reference', 'ref', 'trans ref', 'cheque'],
            'credit': ['credit', 'cr', 'deposit', 'receipts', 'inflow'],
            'debit': ['debit', 'dr', 'withdrawal', 'payments', 'outflow'],
            'balance': ['balance', 'running balance', 'available'],
        }
    }
    
    # Date format patterns
    DATE_FORMATS = [
        '%Y-%m-%d',
        '%d/%m/%Y',
        '%d-%m-%Y',
        '%m/%d/%Y',
        '%d %b %Y',
        '%d %B %Y',
        '%Y%m%d',
    ]
    
    def __init__(self, bank_code: str = 'generic'):
        """
        Initialize adapter for specific bank.
        
        Args:
            bank_code: Bank code for column mapping
        """
        self.bank_code = bank_code
        self.mapping = self.BANK_MAPPINGS.get(bank_code, self.BANK_MAPPINGS['generic'])
    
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
            file_format: File format (csv, xlsx)
            metadata: Optional parsing hints
            
        Returns:
            List of normalized transactions
        """
        metadata = metadata or {}
        
        if file_format == 'csv':
            return self._parse_csv(file_content, metadata)
        elif file_format in ['xlsx', 'xls']:
            return self._parse_excel(file_content, metadata)
        else:
            raise ValueError(f"Unsupported format: {file_format}")
    
    def _parse_csv(
        self,
        content: bytes,
        metadata: Dict[str, Any]
    ) -> List[NormalizedTransaction]:
        """Parse CSV bank statement."""
        transactions = []
        
        # Try different encodings
        for encoding in ['utf-8', 'latin-1', 'cp1252']:
            try:
                text = content.decode(encoding)
                break
            except UnicodeDecodeError:
                continue
        else:
            raise ValueError("Could not decode file with supported encodings")
        
        # Parse CSV
        reader = csv.DictReader(io.StringIO(text))
        
        # Normalize column names
        if reader.fieldnames:
            col_map = self._map_columns(reader.fieldnames)
        else:
            raise ValueError("CSV has no headers")
        
        statement_date = metadata.get('statement_date', datetime.now())
        batch_id = metadata.get('batch_id', f"{self.bank_code}-{statement_date.strftime('%Y%m%d')}")
        
        for row_num, row in enumerate(reader, start=2):
            try:
                tx = self._parse_row(row, col_map, batch_id, row_num)
                if tx and tx.amount > 0:  # Only include credit transactions
                    transactions.append(tx)
            except Exception as e:
                logger.warning(f"Error parsing row {row_num}: {e}")
                continue
        
        return transactions
    
    def _parse_excel(
        self,
        content: bytes,
        metadata: Dict[str, Any]
    ) -> List[NormalizedTransaction]:
        """Parse Excel bank statement."""
        try:
            import openpyxl
        except ImportError:
            raise ImportError("openpyxl required for Excel parsing. Install with: pip install openpyxl")
        
        transactions = []
        
        workbook = openpyxl.load_workbook(io.BytesIO(content), read_only=True)
        sheet = workbook.active
        
        # Get headers from first row
        rows = list(sheet.iter_rows(values_only=True))
        if not rows:
            raise ValueError("Empty Excel file")
        
        headers = [str(h).lower().strip() if h else '' for h in rows[0]]
        col_map = self._map_columns(headers)
        
        statement_date = metadata.get('statement_date', datetime.now())
        batch_id = metadata.get('batch_id', f"{self.bank_code}-{statement_date.strftime('%Y%m%d')}")
        
        for row_num, row in enumerate(rows[1:], start=2):
            try:
                row_dict = {headers[i]: row[i] for i in range(len(headers)) if i < len(row)}
                tx = self._parse_row(row_dict, col_map, batch_id, row_num)
                if tx and tx.amount > 0:
                    transactions.append(tx)
            except Exception as e:
                logger.warning(f"Error parsing row {row_num}: {e}")
                continue
        
        return transactions
    
    def _map_columns(self, headers: List[str]) -> Dict[str, str]:
        """Map CSV/Excel headers to standardized names."""
        headers_lower = [h.lower().strip() for h in headers]
        col_map = {}
        
        for field, patterns in self.mapping.items():
            for pattern in patterns:
                for header in headers_lower:
                    if pattern.lower() in header:
                        col_map[field] = header
                        break
                if field in col_map:
                    break
        
        return col_map
    
    def _parse_row(
        self,
        row: Dict[str, Any],
        col_map: Dict[str, str],
        batch_id: str,
        row_num: int
    ) -> Optional[NormalizedTransaction]:
        """Parse a single row into a transaction."""
        # Get credit amount
        credit_col = col_map.get('credit')
        if not credit_col:
            return None
        
        credit_value = row.get(credit_col)
        if not credit_value:
            return None
        
        try:
            amount = self._parse_amount(credit_value)
        except (ValueError, InvalidOperation):
            return None
        
        if amount <= 0:
            return None
        
        # Get date
        date_col = col_map.get('date')
        occurred_at = datetime.now()
        if date_col and row.get(date_col):
            occurred_at = self._parse_date(row.get(date_col))
        
        # Get description/narrative
        desc_col = col_map.get('description')
        description = str(row.get(desc_col, '')) if desc_col else ''
        
        # Get reference
        ref_col = col_map.get('reference')
        reference = str(row.get(ref_col, '')) if ref_col else ''
        
        # Generate unique provider_tx_id
        provider_tx_id = f"{batch_id}-R{row_num:06d}"
        
        # Extract payer info from narrative
        payer_info = self._extract_payer_info(description)
        
        return NormalizedTransaction(
            provider_code=self.PROVIDER_CODE,
            provider_tx_id=provider_tx_id,
            amount=amount,
            fee_amount=Decimal('0'),
            net_amount=amount,
            currency='KES',
            payer_phone=payer_info.get('phone'),
            payer_name=payer_info.get('name'),
            payer_account=payer_info.get('account'),
            payment_reference=reference,
            narrative=description,
            status='completed',
            occurred_at=occurred_at,
            settled_at=occurred_at,
            raw_payload={
                'row_number': row_num,
                'raw_row': {k: str(v) if v else None for k, v in row.items()}
            },
            provider_batch_id=batch_id
        )
    
    def _parse_amount(self, value: Any) -> Decimal:
        """Parse amount from various formats."""
        if value is None:
            return Decimal('0')
        
        if isinstance(value, (int, float)):
            return Decimal(str(value))
        
        # Clean string
        value = str(value).strip()
        value = value.replace(',', '').replace(' ', '')
        
        # Remove currency symbols
        value = re.sub(r'[KEShs\.]+', '', value, flags=re.IGNORECASE)
        
        # Handle parentheses as negative
        if value.startswith('(') and value.endswith(')'):
            value = '-' + value[1:-1]
        
        # Handle CR/DR suffix
        value = re.sub(r'\s*(CR|DR)$', '', value, flags=re.IGNORECASE)
        
        if not value or value == '-':
            return Decimal('0')
        
        return Decimal(value)
    
    def _parse_date(self, value: Any) -> datetime:
        """Parse date from various formats."""
        if isinstance(value, datetime):
            return value
        
        value = str(value).strip()
        
        for fmt in self.DATE_FORMATS:
            try:
                return datetime.strptime(value, fmt)
            except ValueError:
                continue
        
        # Try with dateutil as fallback
        try:
            from dateutil import parser
            return parser.parse(value)
        except:
            return datetime.now()
    
    def _extract_payer_info(self, narrative: str) -> Dict[str, Optional[str]]:
        """Extract payer information from transaction narrative."""
        result = {
            'phone': None,
            'name': None,
            'account': None
        }
        
        if not narrative:
            return result
        
        narrative = narrative.upper()
        
        # Extract phone number (254XXXXXXXXX or 07XXXXXXXX)
        phone_patterns = [
            r'254\d{9}',  # International format
            r'07\d{8}',   # Local format
            r'01\d{8}',   # Nairobi format
        ]
        for pattern in phone_patterns:
            match = re.search(pattern, narrative)
            if match:
                phone = match.group()
                if phone.startswith('07') or phone.startswith('01'):
                    phone = '254' + phone[1:]
                result['phone'] = phone
                break
        
        # Common M-Pesa narrative patterns
        mpesa_patterns = [
            r'FROM\s+(\d+)\s+([A-Z\s]+)',  # FROM 254xxx NAME
            r'([A-Z\s]+)\s+254\d{9}',       # NAME 254xxx
        ]
        for pattern in mpesa_patterns:
            match = re.search(pattern, narrative)
            if match:
                groups = match.groups()
                if len(groups) >= 2:
                    result['name'] = groups[1].strip() if groups[1] else groups[0].strip()
                break
        
        return result
    
    def detect_format(
        self,
        file_content: bytes,
        filename: str
    ) -> Optional[str]:
        """Detect file format from content/filename."""
        filename_lower = filename.lower()
        
        if filename_lower.endswith('.csv'):
            return 'csv'
        elif filename_lower.endswith('.xlsx'):
            return 'xlsx'
        elif filename_lower.endswith('.xls'):
            return 'xls'
        
        # Try to detect from content
        if file_content[:4] == b'PK\x03\x04':  # ZIP signature (XLSX)
            return 'xlsx'
        if b'\xd0\xcf\x11\xe0' in file_content[:8]:  # OLE signature (XLS)
            return 'xls'
        
        # Try as CSV
        try:
            file_content.decode('utf-8')
            return 'csv'
        except:
            pass
        
        return None


# Factory function
def create_bank_adapter(bank_code: str) -> KenyaBankStatementAdapter:
    """Create bank statement adapter for specific bank."""
    return KenyaBankStatementAdapter(bank_code)









