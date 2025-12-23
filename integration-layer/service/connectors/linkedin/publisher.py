"""
LinkedIn publisher.
"""
import requests
import logging
from django.conf import settings

logger = logging.getLogger(__name__)


class LinkedInPublisher:
    """LinkedIn API publisher."""
    
    def __init__(self):
        self.api_url = settings.LINKEDIN_API_URL
        self.access_token = self._get_access_token()
    
    def _get_access_token(self):
        """Get LinkedIn access token."""
        from core.models.oauth import OAuthToken, OAuthProvider
        token = OAuthToken.objects.filter(provider=OAuthProvider.LINKEDIN).first()
        if not token or token.is_expired:
            raise ValueError("LinkedIn OAuth token not available or expired")
        return token.access_token
    
    def publish(self, draft_id):
        """Publish post to LinkedIn."""
        # Simplified - would fetch draft and publish
        logger.info(f"Publishing to LinkedIn for draft {draft_id}")
        return {"post_id": "linkedin-post-id"}





