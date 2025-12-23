"""Period close service."""

from django.db import transaction
from django.core.exceptions import ValidationError

from finance.models import AccountingPeriod
from finance.models.audit import AuditEvent


class PeriodCloseService:
    """Service for period closing operations."""
    
    @staticmethod
    @transaction.atomic
    def soft_close_period(period_id, user):
        """
        Soft close an accounting period.
        
        Args:
            period_id: Period ID
            user: User performing closure
        
        Returns:
            Tuple of (period, checklist_results)
        """
        period = AccountingPeriod.objects.get(id=period_id)
        checklist_results = period.soft_close(user)
        
        AuditEvent.log_event(
            event_type='PERIOD_SOFT_CLOSED',
            user=user,
            entity_type='AccountingPeriod',
            entity_id=period.id,
            action='CLOSE',
            new_values={
                'period_name': period.period_name,
                'status': period.status,
            },
            description=f"Period {period.period_name} soft closed"
        )
        
        return period, checklist_results
    
    @staticmethod
    @transaction.atomic
    def hard_close_period(period_id, user):
        """
        Hard close an accounting period.
        
        Args:
            period_id: Period ID
            user: User performing closure
        
        Returns:
            Tuple of (period, checklist_results)
        """
        period = AccountingPeriod.objects.get(id=period_id)
        checklist_results = period.hard_close(user)
        
        AuditEvent.log_event(
            event_type='PERIOD_HARD_CLOSED',
            user=user,
            entity_type='AccountingPeriod',
            entity_id=period.id,
            action='CLOSE',
            new_values={
                'period_name': period.period_name,
                'status': period.status,
            },
            description=f"Period {period.period_name} hard closed"
        )
        
        return period, checklist_results
    
    @staticmethod
    @transaction.atomic
    def lock_period(period_id, user):
        """
        Lock an accounting period permanently.
        
        Args:
            period_id: Period ID
            user: User performing lock
        
        Returns:
            AccountingPeriod instance
        """
        period = AccountingPeriod.objects.get(id=period_id)
        period.lock(user)
        
        AuditEvent.log_event(
            event_type='PERIOD_LOCKED',
            user=user,
            entity_type='AccountingPeriod',
            entity_id=period.id,
            action='LOCK',
            new_values={
                'period_name': period.period_name,
                'status': period.status,
            },
            description=f"Period {period.period_name} locked"
        )
        
        return period
    
    @staticmethod
    def get_period_checklist_status(period_id):
        """
        Get checklist status for a period.
        
        Args:
            period_id: Period ID
        
        Returns:
            Dictionary of checklist results
        """
        period = AccountingPeriod.objects.get(id=period_id)
        return period.run_close_checklist()
    
    @staticmethod
    def get_open_periods():
        """
        Get all open accounting periods.
        
        Returns:
            QuerySet of open periods
        """
        return AccountingPeriod.objects.filter(status='OPEN').order_by('-year', '-period_number')





