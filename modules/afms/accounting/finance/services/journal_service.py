"""Journal service for creating and managing journals."""

from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone

from finance.models import (
    Journal,
    JournalLine,
    JournalType,
    PostingProfile,
    ReasonCode,
    Account,
    AccountingPeriod,
)
from finance.models.audit import AuditEvent
from finance.constants import JournalStatus


class JournalService:
    """Service for journal operations."""
    
    @staticmethod
    @transaction.atomic
    def create_journal(journal_data, lines_data, user):
        """
        Create a new journal with lines.
        
        Args:
            journal_data: Dictionary of journal fields
            lines_data: List of dictionaries for journal lines
            user: User creating the journal
        
        Returns:
            Journal instance
        
        Raises:
            ValidationError: If data is invalid
        """
        # Validate journal data
        JournalService._validate_journal_data(journal_data, lines_data)
        
        # Get or create journal type
        journal_type = JournalType.objects.get(code=journal_data['journal_type'])
        
        # Get period for journal date
        period = AccountingPeriod.get_period_for_date(journal_data['journal_date'])
        
        # Create journal
        journal = Journal.objects.create(
            journal_date=journal_data['journal_date'],
            journal_type=journal_type,
            posting_profile=journal_data.get('posting_profile'),
            source_module=journal_data.get('source_module', 'MANUAL'),
            source_document_id=journal_data.get('source_document_id'),
            source_document_type=journal_data.get('source_document_type'),
            description=journal_data['description'],
            reason_code=journal_data.get('reason_code'),
            period=period,
            idempotency_key=journal_data.get('idempotency_key'),
            created_by=user,
        )
        
        # Create journal lines
        for idx, line_data in enumerate(lines_data, 1):
            JournalService._create_journal_line(journal, idx, line_data)
        
        # Validate balance
        journal.validate_balance()
        
        return journal
    
    @staticmethod
    def _validate_journal_data(journal_data, lines_data):
        """Validate journal data before creation."""
        # Check required fields
        required_fields = ['journal_date', 'journal_type', 'description']
        for field in required_fields:
            if field not in journal_data:
                raise ValidationError(f"Missing required field: {field}")
        
        # Check lines
        if not lines_data:
            raise ValidationError("Journal must have at least one line")
        
        # Validate balance
        total_debit = sum(Decimal(str(line.get('debit_amount', 0))) for line in lines_data)
        total_credit = sum(Decimal(str(line.get('credit_amount', 0))) for line in lines_data)
        
        if abs(total_debit - total_credit) > Decimal('0.01'):
            raise ValidationError(
                f"Journal not balanced. Debit: {total_debit}, Credit: {total_credit}"
            )
    
    @staticmethod
    def _create_journal_line(journal, line_number, line_data):
        """Create a single journal line."""
        account = Account.objects.get(id=line_data['account_id'])
        
        line = JournalLine.objects.create(
            journal=journal,
            line_number=line_number,
            account=account,
            debit_amount=Decimal(str(line_data.get('debit_amount', 0))),
            credit_amount=Decimal(str(line_data.get('credit_amount', 0))),
            currency=line_data.get('currency', 'KES'),
            exchange_rate=Decimal(str(line_data.get('exchange_rate', 1))),
            dimension_parcel_id=line_data.get('dimension_parcel_id'),
            dimension_plot_id=line_data.get('dimension_plot_id'),
            dimension_staff_id=line_data.get('dimension_staff_id'),
            dimension_channel_id=line_data.get('dimension_channel_id'),
            description=line_data.get('description', ''),
            metadata=line_data.get('metadata', {}),
        )
        
        return line
    
    @staticmethod
    @transaction.atomic
    def post_journal(journal_id, user):
        """
        Post a journal to the general ledger.
        
        Args:
            journal_id: Journal ID
            user: User posting the journal
        
        Returns:
            Posted Journal instance
        """
        journal = Journal.objects.get(id=journal_id)
        journal.post(user)
        
        AuditEvent.log_event(
            event_type='JOURNAL_POSTED',
            user=user,
            entity_type='Journal',
            entity_id=journal.id,
            action='POST',
            new_values={
                'journal_number': journal.journal_number,
                'status': journal.status,
                'posted_at': str(journal.posted_at),
            },
            description=f"Journal {journal.journal_number} posted"
        )
        
        return journal
    
    @staticmethod
    @transaction.atomic
    def reverse_journal(journal_id, user, reversal_date, reason):
        """
        Create a reversal journal for a posted journal.
        
        Args:
            journal_id: Original journal ID
            user: User creating reversal
            reversal_date: Date of reversal
            reason: Reason for reversal
        
        Returns:
            Reversal Journal instance
        """
        original_journal = Journal.objects.get(id=journal_id)
        reversal = original_journal.create_reversal(user, reversal_date, reason)
        
        AuditEvent.log_event(
            event_type='JOURNAL_REVERSED',
            user=user,
            entity_type='Journal',
            entity_id=original_journal.id,
            action='REVERSE',
            new_values={
                'reversal_journal_number': reversal.journal_number,
                'reversal_date': str(reversal_date),
                'reason': reason,
            },
            description=f"Journal {original_journal.journal_number} reversed"
        )
        
        return reversal
    
    @staticmethod
    def get_journal_balance_check(journal_id):
        """
        Get balance check details for a journal.
        
        Args:
            journal_id: Journal ID
        
        Returns:
            Dictionary with balance details
        """
        journal = Journal.objects.get(id=journal_id)
        lines = journal.lines.all()
        
        total_debit = sum(line.debit_amount for line in lines)
        total_credit = sum(line.credit_amount for line in lines)
        difference = abs(total_debit - total_credit)
        
        return {
            'journal_number': journal.journal_number,
            'total_debit': total_debit,
            'total_credit': total_credit,
            'difference': difference,
            'balanced': difference <= Decimal('0.01'),
            'lines_count': lines.count(),
        }
    
    @staticmethod
    def get_account_activity(account_id, start_date, end_date):
        """
        Get journal line activity for an account.
        
        Args:
            account_id: Account ID
            start_date: Start date
            end_date: End date
        
        Returns:
            QuerySet of JournalLines
        """
        return JournalLine.objects.filter(
            account_id=account_id,
            journal__journal_date__gte=start_date,
            journal__journal_date__lte=end_date,
            journal__status=JournalStatus.POSTED,
        ).select_related('journal', 'account').order_by('journal__journal_date')





