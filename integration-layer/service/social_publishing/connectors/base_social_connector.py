"""
Base connector for social media platforms.
"""
import json
import logging
import time
from abc import ABC, abstractmethod
from typing import Dict, Any, Optional, Tuple
from urllib.parse import urlencode
import requests
from django.core.cache import cache
from django.utils import timezone
from core.models.oauth import OAuthToken

logger = logging.getLogger(__name__)


class SocialConnectorBase(ABC):
    """
    Abstract base class for social media platform connectors.
    """

    # Platform-specific constants
    PLATFORM_NAME = None
    BASE_URL = None
    TOKEN_URL = None
    AUTH_URL = None

    # Rate limiting
    RATE_LIMIT_REQUESTS = 100  # requests per window
    RATE_LIMIT_WINDOW = 900    # 15 minutes in seconds

    def __init__(self, account_id: str):
        self.account_id = account_id
        self.logger = logging.getLogger(f"{__name__}.{self.__class__.__name__}")
        self._token = None
        self._last_request_time = 0

    def _get_access_token(self) -> Optional[str]:
        """Get valid access token for the platform."""
        if self._token:
            return self._token

        try:
            # Get token from OAuth model
            oauth_token = OAuthToken.objects.get(
                provider=self.PLATFORM_NAME,
                account_id=self.account_id,
                is_active=True
            )

            # Check if token is expired
            if oauth_token.is_expired():
                # Attempt refresh
                refreshed = self._refresh_token(oauth_token)
                if refreshed:
                    self._token = oauth_token.access_token
                else:
                    self.logger.error(f"Failed to refresh token for {self.PLATFORM_NAME} account {self.account_id}")
                    return None
            else:
                self._token = oauth_token.access_token

            return self._token

        except OAuthToken.DoesNotExist:
            self.logger.error(f"No OAuth token found for {self.PLATFORM_NAME} account {self.account_id}")
            return None

    def _refresh_token(self, oauth_token: OAuthToken) -> bool:
        """Refresh an expired OAuth token."""
        if not oauth_token.refresh_token:
            return False

        try:
            refresh_data = {
                'grant_type': 'refresh_token',
                'refresh_token': oauth_token.refresh_token,
                'client_id': self._get_client_id(),
                'client_secret': self._get_client_secret(),
            }

            response = requests.post(
                self.TOKEN_URL,
                data=refresh_data,
                headers={'Content-Type': 'application/x-www-form-urlencoded'},
                timeout=30
            )

            if response.status_code == 200:
                token_data = response.json()
                oauth_token.access_token = token_data['access_token']
                oauth_token.expires_at = timezone.now() + timezone.timedelta(seconds=token_data.get('expires_in', 3600))

                if 'refresh_token' in token_data:
                    oauth_token.refresh_token = token_data['refresh_token']

                oauth_token.save()
                return True
            else:
                self.logger.error(f"Token refresh failed: {response.status_code} - {response.text}")
                return False

        except Exception as e:
            self.logger.error(f"Token refresh error: {str(e)}")
            return False

    def _make_request(self, method: str, endpoint: str, data: Dict = None,
                     params: Dict = None, files: Dict = None) -> Tuple[Optional[Dict], Optional[str]]:
        """
        Make authenticated request to platform API.
        Returns (response_data, error_message)
        """
        # Rate limiting check
        if not self._check_rate_limit():
            return None, "Rate limit exceeded"

        token = self._get_access_token()
        if not token:
            return None, "No valid access token"

        url = f"{self.BASE_URL}{endpoint}"
        headers = self._get_auth_headers(token)

        if data and not files:
            headers['Content-Type'] = 'application/json'
            data = json.dumps(data)

        try:
            self._last_request_time = time.time()

            response = requests.request(
                method=method,
                url=url,
                headers=headers,
                data=data,
                params=params,
                files=files,
                timeout=30
            )

            # Handle rate limiting
            if response.status_code == 429:
                retry_after = int(response.headers.get('Retry-After', 60))
                self._handle_rate_limit(retry_after)
                return None, f"Rate limited, retry after {retry_after} seconds"

            # Handle token expiration
            if response.status_code == 401:
                # Clear cached token and retry once
                self._token = None
                token = self._get_access_token()
                if token:
                    headers = self._get_auth_headers(token)
                    response = requests.request(
                        method=method,
                        url=url,
                        headers=headers,
                        data=data,
                        params=params,
                        files=files,
                        timeout=30
                    )

            if response.status_code >= 200 and response.status_code < 300:
                return response.json() if response.content else {}, None
            else:
                error_msg = f"API error {response.status_code}: {response.text}"
                self.logger.error(error_msg)
                return None, error_msg

        except requests.RequestException as e:
            error_msg = f"Request failed: {str(e)}"
            self.logger.error(error_msg)
            return None, error_msg

    def _check_rate_limit(self) -> bool:
        """Check if we're within rate limits."""
        cache_key = f"rate_limit_{self.PLATFORM_NAME}_{self.account_id}"
        current_window = int(time.time() / self.RATE_LIMIT_WINDOW)

        # Get current request count for this window
        window_key = f"{cache_key}_{current_window}"
        request_count = cache.get(window_key, 0)

        if request_count >= self.RATE_LIMIT_REQUESTS:
            return False

        # Increment counter
        cache.set(window_key, request_count + 1, timeout=self.RATE_LIMIT_WINDOW * 2)
        return True

    def _handle_rate_limit(self, retry_after: int):
        """Handle rate limiting by backing off."""
        cache_key = f"rate_limit_backoff_{self.PLATFORM_NAME}_{self.account_id}"
        cache.set(cache_key, True, timeout=retry_after)

    def _get_auth_headers(self, token: str) -> Dict[str, str]:
        """Get authentication headers for API requests."""
        return {
            'Authorization': f'Bearer {token}',
            'User-Agent': 'UrbanHive-SocialPublisher/1.0'
        }

    @abstractmethod
    def _get_client_id(self) -> str:
        """Get OAuth client ID."""
        pass

    @abstractmethod
    def _get_client_secret(self) -> str:
        """Get OAuth client secret."""
        pass

    @abstractmethod
    def post_content(self, content: str, media_urls: list = None,
                    scheduled_time: str = None) -> Tuple[Optional[str], Optional[str]]:
        """
        Post content to the platform.
        Returns (post_id, error_message)
        """
        pass

    @abstractmethod
    def get_post_status(self, post_id: str) -> Tuple[Optional[Dict], Optional[str]]:
        """
        Get status of a posted content.
        Returns (status_data, error_message)
        """
        pass

    @abstractmethod
    def delete_post(self, post_id: str) -> bool:
        """
        Delete a post from the platform.
        Returns success boolean.
        """
        pass

    @abstractmethod
    def validate_content(self, content: str, media_urls: list = None) -> Dict:
        """
        Validate content against platform requirements.
        Returns validation results.
        """
        pass

    def get_account_info(self) -> Tuple[Optional[Dict], Optional[str]]:
        """Get account information."""
        # Default implementation - override in subclasses
        return None, "Not implemented"

    def test_connection(self) -> bool:
        """Test connection to the platform."""
        info, error = self.get_account_info()
        return info is not None
