"""
Middleware to assign A/B test variants to users.
"""
import logging
from django.utils.cache import patch_vary_headers
from ab_testing.models import ABTest, UserVariantAssignment

logger = logging.getLogger(__name__)


class ABTestingMiddleware:
    """
    Middleware to assign A/B test variants to users.
    
    This middleware:
    - Checks for active A/B tests
    - Assigns variants based on consistent hashing
    - Stores assignments in database
    - Adds variant information to request object
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        """Process request and assign variants."""
        # Get or create session ID
        if not request.session.session_key:
            request.session.create()
        session_id = request.session.session_key
        
        # Get user (if authenticated)
        user = request.user if request.user.is_authenticated else None
        
        # Get active A/B tests
        active_tests = ABTest.objects.filter(status="active")
        
        # Check each active test
        request.ab_tests = {}
        request.ab_variants = {}
        
        for test in active_tests:
            # Check if test is active (within date range)
            if not test.is_active:
                continue
            
            try:
                # Get or create assignment
                assignment = self.get_or_create_assignment(test, user, session_id)
                
                if assignment:
                    variant = assignment.variant
                    variant_name = test.variant_a_name if variant == "A" else test.variant_b_name
                    
                    # Add to request object
                    request.ab_tests[test.name] = {
                        "test_id": test.id,
                        "variant": variant,
                        "variant_name": variant_name,
                        "conversion_goal": test.conversion_goal,
                    }
                    request.ab_variants[test.name] = variant
                    
            except Exception as e:
                logger.error(
                    f"Error assigning variant for test {test.name}: {str(e)}",
                    exc_info=True,
                )
                # Continue with other tests even if one fails
        
        response = self.get_response(request)
        
        # Add variant info to response headers (optional, for debugging)
        if request.ab_variants:
            variant_header = ",".join([
                f"{name}:{variant}"
                for name, variant in request.ab_variants.items()
            ])
            response["X-AB-Tests"] = variant_header
        
        return response
    
    def get_or_create_assignment(self, test, user, session_id):
        """
        Get or create variant assignment for user/session.
        
        Args:
            test: ABTest instance
            user: User instance or None
            session_id: Session ID string
        
        Returns:
            UserVariantAssignment instance
        """
        # Try to get existing assignment
        if user:
            assignment = UserVariantAssignment.objects.filter(
                test=test,
                user=user,
            ).first()
        else:
            assignment = UserVariantAssignment.objects.filter(
                test=test,
                session_id=session_id,
                user__isnull=True,
            ).first()
        
        if assignment:
            return assignment
        
        # Create new assignment
        variant = test.get_variant_for_user(user if user else session_id)
        
        assignment = UserVariantAssignment.objects.create(
            test=test,
            user=user,
            session_id=session_id,
            variant=variant,
        )
        
        logger.debug(
            f"Assigned variant {variant} for test {test.name} "
            f"to {'user ' + str(user.id) if user else 'session ' + session_id[:20]}"
        )
        
        return assignment


class ABTestingVaryMiddleware:
    """
    Middleware to add Vary header for A/B test caching.
    
    This ensures different variants get different cached responses.
    """
    
    def __init__(self, get_response):
        self.get_response = get_response
    
    def __call__(self, request):
        response = self.get_response(request)
        
        # Add Vary header if A/B tests are active
        if hasattr(request, "ab_variants") and request.ab_variants:
            # Add session ID to vary header for A/B test differentiation
            patch_vary_headers(response, ["Cookie", "X-AB-Tests"])
        
        return response

