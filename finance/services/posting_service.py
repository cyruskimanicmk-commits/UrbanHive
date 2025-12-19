"""Posting service for automated journal creation."""

from decimal import Decimal
from django.db import transaction
from django.core.exceptions import ValidationError

from finance.models import (
    Journal,
    JournalLine,
    JournalType,
    PostingProfile,
    TaxInvoice,
    Receipt,
    CreditNote,
    Refund,
    Account,
)
from finance.constants import JournalType as JournalTypeEnum
from .journal_service import JournalService


class PostingService:
    """Service for automatic posting based on business events."""
    
    @staticmethod
    @transaction.atomic
    def post_invoice(invoice_id, user):
        """
        Create and post journal for tax invoice.
        
        Args:
            invoice_id: TaxInvoice ID
            user: User posting
        
        Returns:
            Journal instance
        """
        invoice = TaxInvoice.objects.select_related('quotation').get(id=invoice_id)
        
        # Get accounts (these should be configurable in posting profile)
        accounts_receivable = Account.objects.get(code__startswith='1200')  # AR control
        revenue_account = Account.objects.get(code__startswith='4100')  # Sales revenue
        vat_payable = Account.objects.get(code__startswith='2300') if invoice.vat_applicable else None
        
        # Prepare journal lines
        lines_data = [
            {
                'account_id': accounts_receivable.id,
                'debit_amount': invoice.total_amount,
                'credit_amount': 0,
                'description': f"AR for invoice {invoice.invoice_number} - {invoice.customer_name}",
                'dimension_parcel_id': invoice.parcel_id,
                'dimension_plot_id': invoice.plot_id,
            },
            {
                'account_id': revenue_account.id,
                'debit_amount': 0,
                'credit_amount': invoice.subtotal,
                'description': f"Revenue from invoice {invoice.invoice_number}",
                'dimension_parcel_id': invoice.parcel_id,
                'dimension_plot_id': invoice.plot_id,
            },
        ]
        
        # Add VAT line if applicable
        if invoice.vat_applicable and vat_payable:
            lines_data.append({
                'account_id': vat_payable.id,
                'debit_amount': 0,
                'credit_amount': invoice.vat_amount,
                'description': f"VAT on invoice {invoice.invoice_number}",
            })
        
        # Create journal
        journal_data = {
            'journal_date': invoice.invoice_date,
            'journal_type': JournalTypeEnum.SALE,
            'description': f"Sale - Invoice {invoice.invoice_number}",
            'source_module': 'SALES',
            'source_document_id': invoice.id,
            'source_document_type': 'TaxInvoice',
        }
        
        journal = JournalService.create_journal(journal_data, lines_data, user)
        JournalService.post_journal(journal.id, user)
        
        # Link journal to invoice
        invoice.journal = journal
        invoice.save(update_fields=['journal'])
        
        return journal
    
    @staticmethod
    @transaction.atomic
    def post_receipt(receipt_id, user):
        """
        Create and post journal for receipt.
        
        Args:
            receipt_id: Receipt ID
            user: User posting
        
        Returns:
            Journal instance
        """
        receipt = Receipt.objects.select_related('invoice', 'cashbook', 'bank_account').get(id=receipt_id)
        
        # Get accounts
        accounts_receivable = Account.objects.get(code__startswith='1200')
        
        # Determine cash/bank account
        if receipt.cashbook:
            cash_account = receipt.cashbook.account
        elif receipt.bank_account:
            cash_account = receipt.bank_account.account
        else:
            raise ValidationError("Receipt must have cashbook or bank account")
        
        # Prepare journal lines
        lines_data = [
            {
                'account_id': cash_account.id,
                'debit_amount': receipt.amount,
                'credit_amount': 0,
                'description': f"Receipt {receipt.receipt_number} from {receipt.customer_name}",
            },
            {
                'account_id': accounts_receivable.id,
                'debit_amount': 0,
                'credit_amount': receipt.amount,
                'description': f"Receipt for invoice {receipt.invoice.invoice_number if receipt.invoice else 'N/A'}",
            },
        ]
        
        # Create journal
        journal_data = {
            'journal_date': receipt.receipt_date,
            'journal_type': JournalTypeEnum.RECEIPT,
            'description': f"Receipt {receipt.receipt_number}",
            'source_module': 'SALES',
            'source_document_id': receipt.id,
            'source_document_type': 'Receipt',
        }
        
        journal = JournalService.create_journal(journal_data, lines_data, user)
        JournalService.post_journal(journal.id, user)
        
        # Link journal and update receipt status
        receipt.journal = journal
        receipt.status = 'POSTED'
        receipt.save(update_fields=['journal', 'status'])
        
        # Update cashbook/bank balance
        if receipt.cashbook:
            receipt.cashbook.update_balance(receipt.amount, 'RECEIPT')
        elif receipt.bank_account:
            receipt.bank_account.current_balance += receipt.amount
            receipt.bank_account.save(update_fields=['current_balance'])
        
        return journal
    
    @staticmethod
    @transaction.atomic
    def post_credit_note(credit_note_id, user):
        """
        Create and post journal for credit note.
        
        Args:
            credit_note_id: CreditNote ID
            user: User posting
        
        Returns:
            Journal instance
        """
        credit_note = CreditNote.objects.select_related('original_invoice', 'reason_code').get(id=credit_note_id)
        
        # Get accounts
        accounts_receivable = Account.objects.get(code__startswith='1200')
        revenue_account = Account.objects.get(code__startswith='4100')
        
        # Prepare journal lines (reverse of original invoice)
        lines_data = [
            {
                'account_id': revenue_account.id,
                'debit_amount': credit_note.amount,
                'credit_amount': 0,
                'description': f"Credit note {credit_note.credit_note_number} - {credit_note.reason_code.description}",
            },
            {
                'account_id': accounts_receivable.id,
                'debit_amount': 0,
                'credit_amount': credit_note.amount,
                'description': f"Reduce AR - Credit note {credit_note.credit_note_number}",
            },
        ]
        
        # Create journal
        journal_data = {
            'journal_date': credit_note.credit_note_date,
            'journal_type': JournalTypeEnum.CREDIT_NOTE,
            'description': f"Credit note {credit_note.credit_note_number}",
            'reason_code': credit_note.reason_code,
            'source_module': 'SALES',
            'source_document_id': credit_note.id,
            'source_document_type': 'CreditNote',
        }
        
        journal = JournalService.create_journal(journal_data, lines_data, user)
        JournalService.post_journal(journal.id, user)
        
        # Link journal and update credit note status
        credit_note.journal = journal
        credit_note.status = 'POSTED'
        credit_note.save(update_fields=['journal', 'status'])
        
        return journal
    
    @staticmethod
    @transaction.atomic
    def post_refund(refund_id, user):
        """
        Create and post journal for refund.
        
        Args:
            refund_id: Refund ID
            user: User posting
        
        Returns:
            Journal instance
        """
        refund = Refund.objects.select_related('credit_note').get(id=refund_id)
        
        # Get accounts
        accounts_receivable = Account.objects.get(code__startswith='1200')
        cash_account = Account.objects.get(code__startswith='1100')  # Cash/Bank
        
        # Prepare journal lines
        lines_data = [
            {
                'account_id': accounts_receivable.id,
                'debit_amount': refund.refund_amount,
                'credit_amount': 0,
                'description': f"Refund {refund.refund_number} to {refund.customer_name}",
            },
            {
                'account_id': cash_account.id,
                'debit_amount': 0,
                'credit_amount': refund.refund_amount,
                'description': f"Cash refund {refund.refund_number}",
            },
        ]
        
        # Create journal
        journal_data = {
            'journal_date': refund.refund_date,
            'journal_type': JournalTypeEnum.REFUND,
            'description': f"Refund {refund.refund_number}",
            'source_module': 'SALES',
            'source_document_id': refund.id,
            'source_document_type': 'Refund',
        }
        
        journal = JournalService.create_journal(journal_data, lines_data, user)
        JournalService.post_journal(journal.id, user)
        
        # Link journal and update refund status
        refund.journal = journal
        refund.status = 'PROCESSED'
        refund.save(update_fields=['journal', 'status'])
        
        return journal


