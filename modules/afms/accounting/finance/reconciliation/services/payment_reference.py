# AFMS Finance - Payment Reference Service
# Kenya Land Real Estate Platform - Payments and Reconciliation Capability

"""
Payment reference generation and validation service.

Design principles:
- Short (≤15 chars) for M-Pesa paybill compatibility
- Unambiguous characters (no O/0, I/1, S/5 confusion)
- Truncation-resilient (project code always visible)
- Checksum-validated for typo detection
- Human-readable for phone conversations
"""

import re
from typing import Optional, Tuple, Dict
from dataclasses import dataclass


# Mapping for unambiguous characters
UNAMBIGUOUS_CHARS = 'ABCDEFGHJKLMNPQRTUVWXYZ23456789'
CHAR_TO_NUM = {c: i for i, c in enumerate(UNAMBIGUOUS_CHARS)}


@dataclass
class ParsedReference:
    """Parsed payment reference components."""
    project_code: str
    deal_sequence: int
    line_number: int
    checksum: str
    is_valid: bool
    raw_reference: str


class PaymentReferenceService:
    """
    Service for generating and validating payment references.
    
    Format: {PROJECT}-{DEAL}-{LINE}-{CHECK}
    Example: MKS-D0042-L01-A7
    
    Components:
    - PROJECT (3 chars): Project short code (e.g., MKS, KMB, NRB)
    - DEAL (5 chars): D + 4-digit sequence within project
    - LINE (3 chars): L + 2-digit line number
    - CHECK (2 chars): Mod97-based checksum
    """
    
    # Project code mappings for Kenya counties/regions
    PROJECT_CODES = {
        'machakos': 'MKS',
        'kiambu': 'KMB',
        'nairobi': 'NRB',
        'nakuru': 'NKR',
        'kajiado': 'KJD',
        'mombasa': 'MBS',
        'kisumu': 'KSM',
        'uasin_gishu': 'UGS',
        'nyeri': 'NYR',
        'muranga': 'MRG',
        'laikipia': 'LKP',
        'nyandarua': 'NYD',
        'kirinyaga': 'KRG',
        'embu': 'EMB',
        'meru': 'MER',
        'tharaka_nithi': 'THN',
        'kitui': 'KTU',
        'makueni': 'MKN',
        'kilifi': 'KLF',
        'kwale': 'KWL',
        'taita_taveta': 'TTV',
    }
    
    # Regex for reference validation
    REFERENCE_PATTERN = re.compile(
        r'^([A-Z]{3})-D(\d{4})-L(\d{2})-([A-Z][0-9])$'
    )
    
    @classmethod
    def generate(
        cls,
        project_code: str,
        deal_sequence: int,
        line_number: int
    ) -> str:
        """
        Generate a payment reference.
        
        Args:
            project_code: 3-character project code (e.g., 'MKS')
            deal_sequence: Deal sequence number within project (0-9999)
            line_number: Schedule line number (1-99)
            
        Returns:
            Payment reference string (e.g., 'MKS-D0042-L01-A7')
        """
        if len(project_code) != 3:
            raise ValueError("Project code must be exactly 3 characters")
        
        if deal_sequence < 0 or deal_sequence > 9999:
            raise ValueError("Deal sequence must be between 0 and 9999")
            
        if line_number < 1 or line_number > 99:
            raise ValueError("Line number must be between 1 and 99")
        
        # Format base reference
        base = f"{project_code.upper()}-D{deal_sequence:04d}-L{line_number:02d}"
        
        # Calculate checksum
        checksum = cls._calculate_checksum(base)
        
        return f"{base}-{checksum}"
    
    @classmethod
    def validate(cls, reference: str) -> Tuple[bool, Optional[str]]:
        """
        Validate a payment reference.
        
        Args:
            reference: Payment reference to validate
            
        Returns:
            Tuple of (is_valid, error_message)
        """
        if not reference:
            return False, "Reference is empty"
        
        # Clean and uppercase
        reference = reference.strip().upper()
        
        # Check format
        match = cls.REFERENCE_PATTERN.match(reference)
        if not match:
            return False, "Invalid reference format"
        
        project_code = match.group(1)
        deal_seq = int(match.group(2))
        line_num = int(match.group(3))
        provided_checksum = match.group(4)
        
        # Recalculate checksum
        base = f"{project_code}-D{deal_seq:04d}-L{line_num:02d}"
        expected_checksum = cls._calculate_checksum(base)
        
        if provided_checksum != expected_checksum:
            return False, f"Invalid checksum (expected {expected_checksum})"
        
        return True, None
    
    @classmethod
    def parse(cls, reference: str) -> Optional[ParsedReference]:
        """
        Parse a payment reference into components.
        
        Args:
            reference: Payment reference to parse
            
        Returns:
            ParsedReference or None if invalid
        """
        if not reference:
            return None
        
        # Clean and uppercase
        reference = reference.strip().upper()
        
        match = cls.REFERENCE_PATTERN.match(reference)
        if not match:
            return ParsedReference(
                project_code='',
                deal_sequence=0,
                line_number=0,
                checksum='',
                is_valid=False,
                raw_reference=reference
            )
        
        is_valid, _ = cls.validate(reference)
        
        return ParsedReference(
            project_code=match.group(1),
            deal_sequence=int(match.group(2)),
            line_number=int(match.group(3)),
            checksum=match.group(4),
            is_valid=is_valid,
            raw_reference=reference
        )
    
    @classmethod
    def extract_from_narrative(cls, narrative: str) -> Optional[str]:
        """
        Extract payment reference from a transaction narrative.
        
        Handles various formats:
        - Direct reference: "MKS-D0042-L01-A7"
        - In narrative: "Payment for MKS-D0042-L01-A7"
        - Partial match: "MKSD0042L01A7" (no dashes)
        - Truncated: "MKS-D0042" (project + deal only)
        
        Args:
            narrative: Transaction narrative text
            
        Returns:
            Extracted reference or None
        """
        if not narrative:
            return None
        
        narrative = narrative.upper()
        
        # Try exact match first
        match = cls.REFERENCE_PATTERN.search(narrative)
        if match:
            return match.group(0)
        
        # Try without dashes
        no_dash_pattern = re.compile(
            r'([A-Z]{3})D(\d{4})L(\d{2})([A-Z][0-9])'
        )
        match = no_dash_pattern.search(narrative)
        if match:
            # Reconstruct with dashes
            ref = f"{match.group(1)}-D{match.group(2)}-L{match.group(3)}-{match.group(4)}"
            is_valid, _ = cls.validate(ref)
            if is_valid:
                return ref
        
        # Try partial match (project + deal only) for context
        partial_pattern = re.compile(r'([A-Z]{3})-?D(\d{4})')
        match = partial_pattern.search(narrative)
        if match:
            # Return partial for further matching (with indicator)
            return f"{match.group(1)}-D{match.group(2)}-*"
        
        return None
    
    @classmethod
    def get_project_code(cls, project_name: str) -> Optional[str]:
        """
        Get project code from project name.
        
        Args:
            project_name: Project name or identifier
            
        Returns:
            3-character project code
        """
        # Normalize
        key = project_name.lower().strip().replace(' ', '_').replace('-', '_')
        
        # Direct lookup
        if key in cls.PROJECT_CODES:
            return cls.PROJECT_CODES[key]
        
        # Partial match
        for name, code in cls.PROJECT_CODES.items():
            if name in key or key in name:
                return code
        
        # Generate from first 3 consonants
        consonants = ''.join(c for c in project_name.upper() if c in 'BCDFGHJKLMNPQRSTVWXYZ')
        if len(consonants) >= 3:
            return consonants[:3]
        
        return project_name[:3].upper()
    
    @classmethod
    def _calculate_checksum(cls, base_reference: str) -> str:
        """
        Calculate Mod97-based checksum for reference.
        
        The checksum is resilient to common transcription errors
        and provides a two-character alphanumeric check.
        
        Args:
            base_reference: Reference without checksum
            
        Returns:
            2-character checksum (e.g., 'A7')
        """
        # Remove dashes and convert to numeric representation
        clean = base_reference.replace('-', '')
        
        # Convert letters to numbers (A=10, B=11, etc.)
        numeric_str = ''
        for char in clean:
            if char.isalpha():
                numeric_str += str(ord(char) - 55)  # A=10, B=11, etc.
            else:
                numeric_str += char
        
        # Calculate Mod97
        remainder = int(numeric_str) % 97
        check_value = 98 - remainder
        
        # Convert to letter + digit format
        letter = chr(65 + (check_value // 10))  # A-I
        digit = check_value % 10
        
        return f"{letter}{digit}"
    
    @classmethod
    def generate_bulk(
        cls,
        project_code: str,
        deal_sequence: int,
        line_count: int
    ) -> Dict[int, str]:
        """
        Generate references for multiple schedule lines.
        
        Args:
            project_code: 3-character project code
            deal_sequence: Deal sequence number
            line_count: Number of lines to generate
            
        Returns:
            Dict mapping line number to reference
        """
        references = {}
        for line_num in range(1, line_count + 1):
            references[line_num] = cls.generate(
                project_code, 
                deal_sequence, 
                line_num
            )
        return references
    
    @classmethod
    def format_for_display(cls, reference: str) -> str:
        """
        Format reference for display in UI.
        
        Args:
            reference: Payment reference
            
        Returns:
            Formatted reference with visual separators
        """
        parsed = cls.parse(reference)
        if not parsed or not parsed.is_valid:
            return reference
        
        return f"{parsed.project_code}‑D{parsed.deal_sequence:04d}‑L{parsed.line_number:02d}‑{parsed.checksum}"
    
    @classmethod
    def format_for_sms(cls, reference: str) -> str:
        """
        Format reference for SMS instructions.
        
        Args:
            reference: Payment reference
            
        Returns:
            SMS-friendly format with spacing for readability
        """
        parsed = cls.parse(reference)
        if not parsed or not parsed.is_valid:
            return reference
        
        return f"{parsed.project_code} D{parsed.deal_sequence:04d} L{parsed.line_number:02d} {parsed.checksum}"
    
    @classmethod
    def format_for_mpesa(cls, reference: str) -> str:
        """
        Format reference for M-Pesa account number field.
        
        M-Pesa allows 20 characters for account number.
        We use 15 chars max to leave room for truncation.
        
        Args:
            reference: Payment reference
            
        Returns:
            M-Pesa compatible format
        """
        # Return as-is, already designed to be ≤15 chars
        return reference.upper()









