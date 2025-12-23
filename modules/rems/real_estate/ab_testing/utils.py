"""
Utility functions for A/B testing.
"""
from typing import Optional, Dict, Any
from django.contrib.auth import get_user_model
from real_estate.ab_testing.models import ABTest, UserVariantAssignment

User = get_user_model()


def get_variant_for_test(test_name: str, user=None, session_id: str = None) -> Optional[str]:
    """
    Get assigned variant for a specific test.
    
    Args:
        test_name: Name of the A/B test
        user: User instance (optional)
        session_id: Session ID for anonymous users (optional)
    
    Returns:
        Variant letter ('A' or 'B') or None if test not found/inactive
    """
    try:
        test = ABTest.objects.get(name=test_name, status="active")
        
        if not test.is_active:
            return None
        
        # Get assignment
        if user:
            assignment = UserVariantAssignment.objects.filter(
                test=test,
                user=user,
            ).first()
        elif session_id:
            assignment = UserVariantAssignment.objects.filter(
                test=test,
                session_id=session_id,
                user__isnull=True,
            ).first()
        else:
            return None
        
        if assignment:
            return assignment.variant
        
        # Create assignment if doesn't exist
        variant = test.get_variant_for_user(user if user else session_id)
        
        assignment = UserVariantAssignment.objects.create(
            test=test,
            user=user,
            session_id=session_id or "",
            variant=variant,
        )
        
        return variant
        
    except ABTest.DoesNotExist:
        return None
    except Exception:
        return None


def record_conversion(test_name: str, user=None, session_id: str = None) -> bool:
    """
    Record a conversion for an A/B test.
    
    Args:
        test_name: Name of the A/B test
        user: User instance (optional)
        session_id: Session ID for anonymous users (optional)
    
    Returns:
        True if conversion recorded, False otherwise
    """
    try:
        test = ABTest.objects.get(name=test_name, status="active")
        
        # Get assignment
        if user:
            assignment = UserVariantAssignment.objects.filter(
                test=test,
                user=user,
            ).first()
        elif session_id:
            assignment = UserVariantAssignment.objects.filter(
                test=test,
                session_id=session_id,
                user__isnull=True,
            ).first()
        else:
            return False
        
        if assignment:
            assignment.record_conversion()
            return True
        
        return False
        
    except ABTest.DoesNotExist:
        return False
    except Exception:
        return False


def get_test_statistics(test_name: str) -> Optional[Dict[str, Any]]:
    """
    Get statistics for an A/B test.
    
    Args:
        test_name: Name of the A/B test
    
    Returns:
        Dictionary with test statistics or None
    """
    try:
        test = ABTest.objects.get(name=test_name)
        assignments = UserVariantAssignment.objects.filter(test=test)
        
        variant_a_assignments = assignments.filter(variant="A")
        variant_b_assignments = assignments.filter(variant="B")
        
        variant_a_count = variant_a_assignments.count()
        variant_b_count = variant_b_assignments.count()
        total_count = variant_a_count + variant_b_count
        
        variant_a_conversions = variant_a_assignments.filter(
            conversion_count__gt=0
        ).count()
        variant_b_conversions = variant_b_assignments.filter(
            conversion_count__gt=0
        ).count()
        
        variant_a_rate = (
            (variant_a_conversions / variant_a_count * 100)
            if variant_a_count > 0
            else 0
        )
        variant_b_rate = (
            (variant_b_conversions / variant_b_count * 100)
            if variant_b_count > 0
            else 0
        )
        
        return {
            "test_name": test.name,
            "status": test.status,
            "total_assignments": total_count,
            "variant_a": {
                "name": test.variant_a_name,
                "assignments": variant_a_count,
                "conversions": variant_a_conversions,
                "conversion_rate": round(variant_a_rate, 2),
            },
            "variant_b": {
                "name": test.variant_b_name,
                "assignments": variant_b_count,
                "conversions": variant_b_conversions,
                "conversion_rate": round(variant_b_rate, 2),
            },
            "improvement": round(variant_b_rate - variant_a_rate, 2) if variant_a_rate > 0 else 0,
        }
        
    except ABTest.DoesNotExist:
        return None
    except Exception:
        return None

