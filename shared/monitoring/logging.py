"""
Logging utilities for structured logging and correlation IDs.
"""
import logging
from django.utils.deprecation import MiddlewareMixin

class CorrelationIdFilter(logging.Filter):
    """
    Logging filter to add correlation_id to log records.
    """

    def filter(self, record):
        # Get correlation_id from thread local or context
        # For simplicity, assume it's set in middleware
        correlation_id = getattr(record, 'correlation_id', 'unknown')
        record.correlation_id = correlation_id
        return True
