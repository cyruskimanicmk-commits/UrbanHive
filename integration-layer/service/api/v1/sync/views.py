"""
Desktop sync API views.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from django.utils import timezone
from core.models.lead import Lead
from core.permissions.rbac import has_permission
from core.permissions.permissions import SYNC_PUSH, SYNC_PULL


class SyncPushView(APIView):
    """Push changes from desktop app."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        if not has_permission(request.user, SYNC_PUSH):
            return Response(
                {"error": "Permission denied"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        device_id = request.data.get("device_id")
        changes = request.data.get("changes", [])
        
        if not device_id:
            return Response(
                {"error": "device_id is required"},
                status=status.HTTP_400_BAD_REQUEST
            )
        
        processed_changes = []
        
        for change in changes:
            entity_type = change.get("entity_type")
            entity_id = change.get("entity_id")
            action = change.get("action")
            
            if entity_type == "lead" and action == "update":
                try:
                    lead = Lead.objects.get(id=entity_id)
                    # Update lead fields
                    fields = change.get("fields", {})
                    for field, value in fields.items():
                        if hasattr(lead, field):
                            setattr(lead, field, value)
                    lead.save()
                    
                    # Queue sync to all enabled CRMs
                    from integration_queue.tasks import sync_lead_to_crm_task
                    sync_lead_to_crm_task.delay(str(lead.id))
                    
                    processed_changes.append({
                        "change_id": change.get("change_id"),
                        "status": "processed",
                    })
                except Lead.DoesNotExist:
                    processed_changes.append({
                        "change_id": change.get("change_id"),
                        "status": "error",
                        "error": "Lead not found",
                    })
        
        return Response({
            "processed_changes": processed_changes,
            "sync_timestamp": timezone.now().isoformat(),
        })


class SyncPullView(APIView):
    """Pull changes for desktop app."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request):
        if not has_permission(request.user, SYNC_PULL):
            return Response(
                {"error": "Permission denied"},
                status=status.HTTP_403_FORBIDDEN
            )
        
        last_sync_at = request.query_params.get("last_sync_at")
        device_id = request.query_params.get("device_id")
        
        # Get leads updated since last sync
        leads_query = Lead.objects.all()
        if last_sync_at:
            from datetime import datetime
            try:
                last_sync = datetime.fromisoformat(last_sync_at.replace("Z", "+00:00"))
                leads_query = leads_query.filter(updated_at__gt=last_sync)
            except ValueError:
                pass
        
        leads = leads_query.order_by("updated_at")[:100]
        
        changes = []
        for lead in leads:
            changes.append({
                "entity_type": "lead",
                "entity_id": str(lead.id),
                "action": "update",
                "data": {
                    "email": lead.email,
                    "phone": lead.phone,
                    "first_name": lead.first_name,
                    "last_name": lead.last_name,
                    "status": lead.status,
                    "source": lead.source,
                    "consent_status": lead.consent_status,
                },
                "timestamp": lead.updated_at.isoformat(),
            })
        
        return Response({
            "changes": changes,
            "sync_timestamp": timezone.now().isoformat(),
        })

