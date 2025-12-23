"""
Middleware for correlation IDs in logging.
"""
import uuid
import logging
from django.utils.deprecation import MiddlewareMixin

logger = logging.getLogger(__name__)

class CorrelationIdMiddleware(MiddlewareMixin):
    """
    Middleware to add correlation ID to requests for logging.
    
    Adds a correlation_id to request and logging context.
    """

    def process_request(self, request):
        # Get correlation ID from header or generate new
        correlation_id = request.META.get('HTTP_X_CORRELATION_ID', str(uuid.uuid4()))
        request.correlation_id = correlation_id
        
        # Add to logging context
        logging_context = {'correlation_id': correlation_id}
        logger.info("Request started", extra=logging_context)
        
        return None
    
    def process_response(self, request, response):
        if hasattr(request, 'correlation_id'):
            logging_context = {'correlation_id': request.correlation_id}
            logger.info("Request completed", extra=logging_context)
        
        return response
