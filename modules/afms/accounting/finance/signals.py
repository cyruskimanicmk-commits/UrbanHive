"""Signal handlers for Finance app."""

from django.db.models.signals import post_save, pre_save, post_delete
from django.dispatch import receiver
from django.contrib.auth import get_user_model

from .models import (
    Journal,
    TaxInvoice,
    Receipt,
    CreditNote,
    Refund,
    BankReconciliation,
    MPesaTransaction,
    ApprovalWorkflow,
)
from .models.audit import AuditEvent, OutboxMessage

User = get_user_model()


@receiver(post_save, sender=Journal)
def journal_post_save(sender, instance, created, **kwargs):
    """Handle journal post-save events."""
    if created:
        # Create audit event
        AuditEvent.log_event(
            event_type='JOURNAL_CREATED',
            user=instance.created_by,
            entity_type='Journal',
            entity_id=instance.id,
            action='CREATE',
            new_values={
                'journal_number': instance.journal_number,
                'journal_type': instance.journal_type.code,
                'description': instance.description,
            },
            description=f"Journal {instance.journal_number} created"
        )
    
    # If journal was just posted, publish event
    if instance.status == 'POSTED' and instance.posted_at:
        OutboxMessage.publish_event(
            aggregate_type='Journal',
            aggregate_id=instance.id,
            event_type='finance.journal_posted',
            payload={
                'journal_number': instance.journal_number,
                'journal_date': str(instance.journal_date),
                'amount': str(sum(line.debit_amount for line in instance.lines.all())),
                'source_module': instance.source_module,
                'source_document_id': str(instance.source_document_id) if instance.source_document_id else None,
            }
        )


@receiver(post_save, sender=TaxInvoice)
def tax_invoice_post_save(sender, instance, created, **kwargs):
    """Handle tax invoice post-save events."""
    if created:
        AuditEvent.log_event(
            event_type='INVOICE_CREATED',
            user=instance.created_by,
            entity_type='TaxInvoice',
            entity_id=instance.id,
            action='CREATE',
            new_values={
                'invoice_number': instance.invoice_number,
                'customer_name': instance.customer_name,
                'total_amount': str(instance.total_amount),
            },
            description=f"Invoice {instance.invoice_number} created for {instance.customer_name}"
        )
        
        # Publish event
        OutboxMessage.publish_event(
            aggregate_type='TaxInvoice',
            aggregate_id=instance.id,
            event_type='finance.invoice_created',
            payload={
                'invoice_number': instance.invoice_number,
                'customer_id': str(instance.customer_id),
                'total_amount': str(instance.total_amount),
                'due_date': str(instance.due_date) if instance.due_date else None,
            }
        )
    
    # If invoice fully paid, publish event
    if instance.status == 'FULLY_PAID':
        OutboxMessage.publish_event(
            aggregate_type='TaxInvoice',
            aggregate_id=instance.id,
            event_type='finance.invoice_fully_paid',
            payload={
                'invoice_number': instance.invoice_number,
                'customer_id': str(instance.customer_id),
                'total_amount': str(instance.total_amount),
                'amount_paid': str(instance.amount_paid),
            }
        )


@receiver(post_save, sender=Receipt)
def receipt_post_save(sender, instance, created, **kwargs):
    """Handle receipt post-save events."""
    if created:
        AuditEvent.log_event(
            event_type='RECEIPT_CREATED',
            user=instance.created_by,
            entity_type='Receipt',
            entity_id=instance.id,
            action='CREATE',
            new_values={
                'receipt_number': instance.receipt_number,
                'customer_name': instance.customer_name,
                'amount': str(instance.amount),
                'payment_method': instance.payment_method,
            },
            description=f"Receipt {instance.receipt_number} created"
        )
    
    # If receipt posted, apply to invoice and publish event
    if instance.status == 'POSTED' and instance.invoice:
        instance.invoice.apply_payment(instance.amount)
        
        OutboxMessage.publish_event(
            aggregate_type='Receipt',
            aggregate_id=instance.id,
            event_type='finance.receipt_posted',
            payload={
                'receipt_number': instance.receipt_number,
                'customer_id': str(instance.customer_id),
                'invoice_number': instance.invoice.invoice_number if instance.invoice else None,
                'amount': str(instance.amount),
                'payment_method': instance.payment_method,
            }
        )


@receiver(post_save, sender=MPesaTransaction)
def mpesa_transaction_post_save(sender, instance, created, **kwargs):
    """Handle M-Pesa transaction post-save events."""
    if created:
        # Try auto-matching
        instance.auto_match_receipt()
        
        AuditEvent.log_event(
            event_type='MPESA_TRANSACTION_RECEIVED',
            user=None,  # System generated
            entity_type='MPesaTransaction',
            entity_id=instance.id,
            action='CREATE',
            new_values={
                'mpesa_receipt': instance.mpesa_receipt,
                'sender_phone': instance.sender_phone,
                'amount': str(instance.amount),
                'status': instance.status,
            },
            description=f"M-Pesa transaction {instance.mpesa_receipt} received"
        )


@receiver(post_save, sender=CreditNote)
def credit_note_post_save(sender, instance, created, **kwargs):
    """Handle credit note post-save events."""
    if created:
        AuditEvent.log_event(
            event_type='CREDIT_NOTE_CREATED',
            user=instance.created_by,
            entity_type='CreditNote',
            entity_id=instance.id,
            action='CREATE',
            new_values={
                'credit_note_number': instance.credit_note_number,
                'amount': str(instance.amount),
                'reason': instance.reason_code.code if instance.reason_code else None,
            },
            description=f"Credit note {instance.credit_note_number} created"
        )


@receiver(post_save, sender=Refund)
def refund_post_save(sender, instance, created, **kwargs):
    """Handle refund post-save events."""
    if created:
        AuditEvent.log_event(
            event_type='REFUND_REQUESTED',
            user=instance.created_by,
            entity_type='Refund',
            entity_id=instance.id,
            action='CREATE',
            new_values={
                'refund_number': instance.refund_number,
                'customer_name': instance.customer_name,
                'refund_amount': str(instance.refund_amount),
            },
            description=f"Refund {instance.refund_number} requested"
        )
    
    # If refund processed, publish event
    if instance.status == 'PROCESSED':
        OutboxMessage.publish_event(
            aggregate_type='Refund',
            aggregate_id=instance.id,
            event_type='finance.refund_processed',
            payload={
                'refund_number': instance.refund_number,
                'customer_id': str(instance.customer_id),
                'refund_amount': str(instance.refund_amount),
                'refund_method': instance.refund_method,
            }
        )


@receiver(post_save, sender=ApprovalWorkflow)
def approval_workflow_post_save(sender, instance, created, **kwargs):
    """Handle approval workflow post-save events."""
    if created:
        # Create approval stages
        instance.create_stages()
        
        AuditEvent.log_event(
            event_type='APPROVAL_WORKFLOW_CREATED',
            user=instance.requested_by,
            entity_type='ApprovalWorkflow',
            entity_id=instance.id,
            action='CREATE',
            new_values={
                'workflow_number': instance.workflow_number,
                'workflow_type': instance.workflow_type,
                'transaction_amount': str(instance.transaction_amount),
            },
            description=f"Approval workflow {instance.workflow_number} created"
        )
    
    # If workflow approved or rejected, publish event
    if instance.status in ['APPROVED', 'REJECTED']:
        OutboxMessage.publish_event(
            aggregate_type='ApprovalWorkflow',
            aggregate_id=instance.id,
            event_type=f'finance.workflow_{instance.status.lower()}',
            payload={
                'workflow_number': instance.workflow_number,
                'workflow_type': instance.workflow_type,
                'entity_type': instance.entity_type,
                'entity_id': str(instance.entity_id),
                'status': instance.status,
            }
        )


@receiver(post_save, sender=BankReconciliation)
def bank_reconciliation_post_save(sender, instance, created, **kwargs):
    """Handle bank reconciliation post-save events."""
    if instance.status == 'COMPLETED':
        AuditEvent.log_event(
            event_type='BANK_RECONCILIATION_COMPLETED',
            user=instance.reconciled_by,
            entity_type='BankReconciliation',
            entity_id=instance.id,
            action='RECONCILE',
            new_values={
                'reconciliation_number': instance.reconciliation_number,
                'bank_account': instance.bank_account.account_number,
                'variance': str(instance.variance),
            },
            description=f"Bank reconciliation {instance.reconciliation_number} completed"
        )





