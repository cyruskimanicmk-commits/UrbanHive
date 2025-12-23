"""
X (Twitter) connector for social publishing.
"""
import logging
from typing import Dict, Any, Optional, Tuple, List
from urllib.parse import urlencode
from .base_social_connector import SocialConnectorBase

logger = logging.getLogger(__name__)


class XConnector(SocialConnectorBase):
    """
    Connector for X (formerly Twitter) API v2.
    """

    PLATFORM_NAME = 'x'
    BASE_URL = 'https://api.twitter.com/2'
    TOKEN_URL = 'https://api.twitter.com/2/oauth2/token'
    AUTH_URL = 'https://twitter.com/i/oauth2/authorize'

    # X API rate limits (per 15 minutes)
    RATE_LIMIT_REQUESTS = 300  # 300 requests per 15 minutes for most endpoints

    def _get_client_id(self) -> str:
        """Get X OAuth client ID."""
        # In real implementation, get from secure config
        return 'mock_x_client_id'

    def _get_client_secret(self) -> str:
        """Get X OAuth client secret."""
        # In real implementation, get from secure config
        return 'mock_x_client_secret'

    def post_content(self, content: str, media_urls: List[str] = None,
                    scheduled_time: str = None) -> Tuple[Optional[str], Optional[str]]:
        """
        Post content to X (Twitter).
        """
        # X doesn't support scheduling via API, so ignore scheduled_time

        payload = {'text': content}

        # Handle media attachments
        if media_urls:
            media_ids = []
            for media_url in media_urls:
                media_id = self._upload_media(media_url)
                if media_id:
                    media_ids.append(media_id)

            if media_ids:
                payload['media'] = {'media_ids': media_ids}

        response, error = self._make_request('POST', '/tweets', data=payload)

        if response and 'data' in response:
            return response['data']['id'], None
        else:
            return None, error or "Failed to post tweet"

    def get_post_status(self, post_id: str) -> Tuple[Optional[Dict], Optional[str]]:
        """Get status of a tweet."""
        response, error = self._make_request('GET', f'/tweets/{post_id}')

        if response and 'data' in response:
            tweet_data = response['data']
            return {
                'id': tweet_data['id'],
                'text': tweet_data['text'],
                'created_at': tweet_data['created_at'],
                'public_metrics': tweet_data.get('public_metrics', {}),
                'status': 'posted'
            }, None
        else:
            return None, error or "Failed to get tweet status"

    def delete_post(self, post_id: str) -> bool:
        """Delete a tweet."""
        response, error = self._make_request('DELETE', f'/tweets/{post_id}')

        return response is not None and 'data' in response and response['data'].get('deleted', False)

    def validate_content(self, content: str, media_urls: List[str] = None) -> Dict:
        """Validate content against X requirements."""
        result = {
            'valid': True,
            'issues': [],
            'warnings': [],
            'recommendations': []
        }

        # Character limit
        if len(content) > 280:
            result['valid'] = False
            result['issues'].append(f'Content exceeds 280 character limit ({len(content)} chars)')

        # Check for URLs (they count as 23 characters)
        import re
        urls = re.findall(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', content)
        for url in urls:
            if len(url) > 23:
                result['warnings'].append('URLs longer than 23 characters will be shortened')

        # Media validation
        if media_urls:
            if len(media_urls) > 4:
                result['valid'] = False
                result['issues'].append('Maximum 4 media attachments allowed')

            # Check media types (placeholder - would validate actual files)
            allowed_extensions = ['.jpg', '.jpeg', '.png', '.gif', '.mp4', '.mov']
            for url in media_urls:
                if not any(url.lower().endswith(ext) for ext in allowed_extensions):
                    result['valid'] = False
                    result['issues'].append(f'Unsupported media type in URL: {url}')

        # Check for prohibited content
        prohibited_terms = ['viagra', 'casino', 'lottery']  # Simplified example
        content_lower = content.lower()
        for term in prohibited_terms:
            if term in content_lower:
                result['valid'] = False
                result['issues'].append(f'Prohibited term detected: {term}')

        return result

    def get_account_info(self) -> Tuple[Optional[Dict], Optional[str]]:
        """Get X account information."""
        # Get user info for the authenticated account
        response, error = self._make_request('GET', '/users/me', params={
            'user.fields': 'id,name,username,description,public_metrics,verified'
        })

        if response and 'data' in response:
            user_data = response['data']
            return {
                'id': user_data['id'],
                'name': user_data['name'],
                'username': user_data['username'],
                'description': user_data.get('description', ''),
                'followers_count': user_data.get('public_metrics', {}).get('followers_count', 0),
                'following_count': user_data.get('public_metrics', {}).get('following_count', 0),
                'verified': user_data.get('verified', False)
            }, None
        else:
            return None, error or "Failed to get account info"

    def _upload_media(self, media_url: str) -> Optional[str]:
        """Upload media to X and get media ID."""
        try:
            # In real implementation, download media and upload to X media API
            # For now, return mock media ID
            import hashlib
            media_id = hashlib.md5(media_url.encode()).hexdigest()[:16]
            return media_id
        except Exception as e:
            self.logger.error(f"Media upload failed: {str(e)}")
            return None

    def search_tweets(self, query: str, max_results: int = 10) -> Tuple[Optional[List[Dict]], Optional[str]]:
        """Search for tweets (for research/analytics)."""
        params = {
            'query': query,
            'max_results': min(max_results, 100),
            'tweet.fields': 'id,text,created_at,public_metrics,author_id'
        }

        response, error = self._make_request('GET', '/tweets/search/recent', params=params)

        if response and 'data' in response:
            tweets = []
            for tweet in response['data']:
                tweets.append({
                    'id': tweet['id'],
                    'text': tweet['text'],
                    'created_at': tweet['created_at'],
                    'author_id': tweet['author_id'],
                    'metrics': tweet.get('public_metrics', {})
                })
            return tweets, None
        else:
            return None, error or "Search failed"

    def get_trending_topics(self, location_id: str = '1') -> Tuple[Optional[List[Dict]], Optional[str]]:
        """Get trending topics for analytics."""
        response, error = self._make_request('GET', f'/trends/place.json?id={location_id}')

        if response:
            trends = []
            for trend in response[0].get('trends', [])[:10]:  # Top 10 trends
                trends.append({
                    'name': trend['name'],
                    'volume': trend.get('tweet_volume'),
                    'url': trend.get('url')
                })
            return trends, None
        else:
            return None, error or "Failed to get trends"
