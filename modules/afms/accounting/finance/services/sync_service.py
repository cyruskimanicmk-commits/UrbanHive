"""Sync service for offline-first architecture."""

from django.db import transaction
from django.core.exceptions import ValidationError
from django.utils import timezone
from django.db.models import Q

from finance.models import (
    Journal,
    Receipt,
    TaxInvoice,
    Quotation,
)
from finance.constants import SYNC_SETTINGS


class SyncService:
    """Service for offline sync operations."""
    
    @staticmethod
    def get_changes_since(last_sync_timestamp, user):
        """
        Get all changes since last sync timestamp.
        
        Args:
            last_sync_timestamp: ISO timestamp of last sync
            user: User requesting sync
        
        Returns:
            Dictionary with changes by entity type
        """
        sync_time = timezone.datetime.fromisoformat(last_sync_timestamp)
        
        changes = {
            'quotations': list(
                Quotation.objects.filter(
                    Q(created_at__gt=sync_time) | Q(updated_at__gt=sync_time),
                    created_by=user
                ).values()
            ),
            'invoices': list(
                TaxInvoice.objects.filter(
                    Q(created_at__gt=sync_time) | Q(updated_at__gt=sync_time),
                    created_by=user
                ).values()
            ),
            'receipts': list(
                Receipt.objects.filter(
                    Q(created_at__gt=sync_time) | Q(updated_at__gt=sync_time),
                    created_by=user
                ).values()
            ),
            'journals': list(
                Journal.objects.filter(
                    Q(created_at__gt=sync_time) | Q(updated_at__gt=sync_time),
                    created_by=user
                ).values()
            ),
            'sync_timestamp': timezone.now().isoformat(),
        }
        
        return changes
    
    @staticmethod
    @transaction.atomic
    def apply_client_changes(changes, user):
        """
        Apply changes from client.
        
        Args:
            changes: List of change records
            user: User applying changes
        
        Returns:
            Dictionary with results
        """
        results = {
            'accepted': [],
            'rejected': [],
            'conflicts': [],
        }
        
        for change in changes:
            try:
                result = SyncService._apply_single_change(change, user)
                results['accepted'].append(result)
            except ValidationError as e:
                results['rejected'].append({
                    'change': change,
                    'error': str(e),
                })
            except Exception as e:
                results['conflicts'].append({
                    'change': change,
                    'error': str(e),
                })
        
        return results
    
    @staticmethod
    def _apply_single_change(change, user):
        """
        Apply a single change record.
        
        Args:
            change: Change record dictionary
            user: User applying change
        
        Returns:
            Applied record dictionary
        """
        entity_type = change['entity_type']
        idempotency_key = change.get('idempotency_key')
        
        # Check if already applied (idempotency)
        if entity_type == 'Quotation':
            existing = Quotation.objects.filter(idempotency_key=idempotency_key).first()
            if existing:
                return {'id': str(existing.id), 'status': 'duplicate'}
            
            # Create new quotation
            quotation = Quotation.objects.create(
                **change['data'],
                idempotency_key=idempotency_key,
                created_by=user,
                sync_status='SYNCED',
            )
            quotation.mark_synced()
            return {'id': str(quotation.id), 'status': 'created'}
        
        elif entity_type == 'Receipt':
            existing = Receipt.objects.filter(idempotency_key=idempotency_key).first()
            if existing:
                return {'id': str(existing.id), 'status': 'duplicate'}
            
            receipt = Receipt.objects.create(
                **change['data'],
                idempotency_key=idempotency_key,
                created_by=user,
                sync_status='SYNCED',
            )
            receipt.mark_synced()
            return {'id': str(receipt.id), 'status': 'created'}
        
        else:
            raise ValidationError(f"Unsupported entity type: {entity_type}")
    
    @staticmethod
    def resolve_conflict(conflict_id, resolution, user):
        """
        Resolve a sync conflict.
        
        Args:
            conflict_id: Conflict ID
            resolution: Resolution strategy (SERVER_WINS, CLIENT_WINS, MANUAL)
            user: User resolving conflict
        
        Returns:
            Resolution result
        """
        if resolution == 'SERVER_WINS':
            # Server version takes precedence
            return {'resolution': 'server_wins', 'status': 'resolved'}
        elif resolution == 'CLIENT_WINS':
            # Client version takes precedence
            return {'resolution': 'client_wins', 'status': 'resolved'}
        else:
            # Manual merge required
            return {'resolution': 'manual', 'status': 'pending'}
    
    @staticmethod
    def get_sync_status(user):
        """
        Get sync status for user.
        
        Args:
            user: User to check status for
        
        Returns:
            Dictionary with sync status
        """
        pending_quotations = Quotation.objects.filter(
            created_by=user,
            sync_status='PENDING'
        ).count()
        
        pending_receipts = Receipt.objects.filter(
            created_by=user,
            sync_status='PENDING'
        ).count()
        
        return {
            'pending_quotations': pending_quotations,
            'pending_receipts': pending_receipts,
            'total_pending': pending_quotations + pending_receipts,
            'last_sync': timezone.now().isoformat(),
        }





