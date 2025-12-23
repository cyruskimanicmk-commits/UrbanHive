"""Tax and statutory compliance module for Kenya."""

from .vat import VATReport
from .corporate_tax import CorporateTaxReport
from .stamp_duty import StampDutyRegister

__all__ = [
    'VATReport',
    'CorporateTaxReport',
    'StampDutyRegister',
]





