"""
Social publishing API views.
"""
from rest_framework import status
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework.permissions import IsAuthenticated
from core.permissions.rbac import has_permission, check_permission
from core.permissions.permissions import SOCIAL_DRAFT, SOCIAL_APPROVE, SOCIAL_PUBLISH
from integration_queue.tasks import publish_social_post_task


class SocialDraftView(APIView):
    """Create a social post draft."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request):
        check_permission(request.user, SOCIAL_DRAFT)
        
        platforms = request.data.get("platforms", [])
        content = request.data.get("content", {})
        requires_approval = request.data.get("requires_approval", False)
        
        # Create draft (simplified - would use a SocialPost model)
        draft_data = {
            "id": "draft-uuid",  # Would be generated from model
            "platforms": platforms,
            "content": content,
            "status": "pending_approval" if requires_approval else "draft",
            "created_by": str(request.user.id),
            "created_at": "2024-01-15T10:30:00Z",
        }
        
        # Audit log
        from audit.models import AuditLog
        AuditLog.objects.create(
            user=request.user,
            action="social_post_drafted",
            resource_type="social_post",
            resource_id=draft_data["id"],
            details={"platforms": platforms, "requires_approval": requires_approval},
        )
        
        return Response(draft_data, status=status.HTTP_201_CREATED)


class SocialDraftDetailView(APIView):
    """Get social draft details."""
    permission_classes = [IsAuthenticated]
    
    def get(self, request, draft_id):
        # Simplified - would fetch from SocialPost model
        return Response({"id": draft_id, "status": "draft"})


class SocialDraftApproveView(APIView):
    """Approve a social post draft."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, draft_id):
        check_permission(request.user, SOCIAL_APPROVE)
        
        # Update draft status (simplified)
        # Audit log
        from audit.models import AuditLog
        AuditLog.objects.create(
            user=request.user,
            action="social_post_approved",
            resource_type="social_post",
            resource_id=draft_id,
            details={"approved_by": str(request.user.id)},
        )
        
        return Response({"status": "approved"})


class SocialDraftPublishView(APIView):
    """Publish a social post."""
    permission_classes = [IsAuthenticated]
    
    def post(self, request, draft_id):
        check_permission(request.user, SOCIAL_PUBLISH)
        
        # Queue async task
        publish_social_post_task.delay(draft_id, str(request.user.id))
        
        # Audit log
        from audit.models import AuditLog
        AuditLog.objects.create(
            user=request.user,
            action="social_post_published",
            resource_type="social_post",
            resource_id=draft_id,
            details={"published_by": str(request.user.id)},
        )
        
        return Response({"status": "publishing"})





