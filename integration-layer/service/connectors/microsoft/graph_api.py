"""
Microsoft Graph API base connector.
Microsoft Graph API is the unified API for all Microsoft 365 services.
"""
import requests
import logging
from typing import Dict, Any, Optional, List
from django.conf import settings
from core.models.oauth import OAuthToken, OAuthProvider
from datetime import datetime, timedelta

logger = logging.getLogger(__name__)


class MicrosoftGraphAPIConnector:
    """
    Base connector for Microsoft Graph API.
    This is the primary integration point for all Microsoft 365 services.
    """
    
    GRAPH_API_BASE_URL = "https://graph.microsoft.com/v1.0"
    GRAPH_API_BETA_URL = "https://graph.microsoft.com/beta"
    
    def __init__(self, user_id: Optional[str] = None):
        """
        Initialize Microsoft Graph API connector.
        
        Args:
            user_id: Optional user ID for user-specific operations.
                    If None, uses application permissions.
        """
        self.user_id = user_id
        self.access_token = self._get_access_token()
        self.base_url = self.GRAPH_API_BASE_URL
        self.beta_url = self.GRAPH_API_BETA_URL
    
    def _get_access_token(self) -> str:
        """Get OAuth access token for Microsoft Graph API."""
        # Try to get user-specific token first
        if self.user_id:
            token = OAuthToken.objects.filter(
                provider=OAuthProvider.MICROSOFT_365,
                user_id=self.user_id
            ).first()
            if token and not token.is_expired:
                return token.access_token
        
        # Fall back to system-wide token
        token = OAuthToken.objects.filter(
            provider=OAuthProvider.MICROSOFT_365
        ).first()
        
        if token and not token.is_expired:
            return token.access_token
        
        # Try to refresh token if expired
        if token and token.is_expired and token.refresh_token:
            new_token = self._refresh_access_token(token)
            if new_token:
                return new_token
        
        raise ValueError("Microsoft 365 OAuth token not available or expired")
    
    def _refresh_access_token(self, token: OAuthToken) -> Optional[str]:
        """Refresh Microsoft 365 OAuth access token."""
        try:
            client_id = getattr(settings, "MICROSOFT_365_CLIENT_ID", None)
            client_secret = getattr(settings, "MICROSOFT_365_CLIENT_SECRET", None)
            
            if not client_id or not client_secret:
                logger.error("Microsoft 365 client credentials not configured")
                return None
            
            token_url = "https://login.microsoftonline.com/common/oauth2/v2.0/token"
            
            data = {
                "client_id": client_id,
                "client_secret": client_secret,
                "refresh_token": token.refresh_token,
                "grant_type": "refresh_token",
                "scope": token.scope or "https://graph.microsoft.com/.default",
            }
            
            response = requests.post(token_url, data=data)
            response.raise_for_status()
            
            token_data = response.json()
            
            # Update token in database
            from django.utils import timezone
            token.access_token = token_data["access_token"]
            if "refresh_token" in token_data:
                token.refresh_token = token_data["refresh_token"]
            if "expires_in" in token_data:
                token.expires_at = timezone.now() + timedelta(seconds=token_data["expires_in"])
            token.save()
            
            return token.access_token
            
        except Exception as exc:
            logger.error(f"Error refreshing Microsoft 365 token: {exc}")
            return None
    
    def _get_headers(self, additional_headers: Optional[Dict[str, str]] = None) -> Dict[str, str]:
        """Get authentication headers for API requests."""
        headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Content-Type": "application/json",
        }
        if additional_headers:
            headers.update(additional_headers)
        return headers
    
    def _make_request(
        self,
        method: str,
        endpoint: str,
        data: Optional[Dict[str, Any]] = None,
        params: Optional[Dict[str, Any]] = None,
        use_beta: bool = False,
        headers: Optional[Dict[str, str]] = None,
    ) -> Optional[Dict[str, Any]]:
        """
        Make a request to Microsoft Graph API.
        
        Args:
            method: HTTP method (GET, POST, PUT, PATCH, DELETE)
            endpoint: API endpoint (e.g., "/users", "/me/messages")
            data: Request body data
            params: Query parameters
            use_beta: Use beta API endpoint instead of v1.0
            headers: Additional headers
        
        Returns:
            Response JSON data or None if error
        """
        base_url = self.beta_url if use_beta else self.base_url
        url = f"{base_url}{endpoint}"
        
        request_headers = self._get_headers(headers)
        
        try:
            response = requests.request(
                method=method,
                url=url,
                json=data,
                params=params,
                headers=request_headers,
                timeout=30,
            )
            
            # Handle rate limiting
            if response.status_code == 429:
                retry_after = int(response.headers.get("Retry-After", 60))
                logger.warning(f"Rate limited. Retrying after {retry_after} seconds")
                import time
                time.sleep(retry_after)
                return self._make_request(method, endpoint, data, params, use_beta, headers)
            
            response.raise_for_status()
            
            # Handle empty responses
            if response.status_code == 204:
                return {}
            
            return response.json()
            
        except requests.exceptions.RequestException as exc:
            logger.error(f"Microsoft Graph API request failed: {exc}")
            if hasattr(exc, "response") and exc.response is not None:
                try:
                    error_data = exc.response.json()
                    logger.error(f"Error details: {error_data}")
                except:
                    logger.error(f"Error response: {exc.response.text}")
            return None
    
    def get(self, endpoint: str, params: Optional[Dict[str, Any]] = None, use_beta: bool = False) -> Optional[Dict[str, Any]]:
        """GET request to Microsoft Graph API."""
        return self._make_request("GET", endpoint, params=params, use_beta=use_beta)
    
    def post(self, endpoint: str, data: Optional[Dict[str, Any]] = None, use_beta: bool = False) -> Optional[Dict[str, Any]]:
        """POST request to Microsoft Graph API."""
        return self._make_request("POST", endpoint, data=data, use_beta=use_beta)
    
    def put(self, endpoint: str, data: Optional[Dict[str, Any]] = None, use_beta: bool = False) -> Optional[Dict[str, Any]]:
        """PUT request to Microsoft Graph API."""
        return self._make_request("PUT", endpoint, data=data, use_beta=use_beta)
    
    def patch(self, endpoint: str, data: Optional[Dict[str, Any]] = None, use_beta: bool = False) -> Optional[Dict[str, Any]]:
        """PATCH request to Microsoft Graph API."""
        return self._make_request("PATCH", endpoint, data=data, use_beta=use_beta)
    
    def delete(self, endpoint: str, use_beta: bool = False) -> bool:
        """DELETE request to Microsoft Graph API."""
        result = self._make_request("DELETE", endpoint, use_beta=use_beta)
        return result is not None
    
    def get_paged_results(
        self,
        endpoint: str,
        params: Optional[Dict[str, Any]] = None,
        use_beta: bool = False,
        max_results: Optional[int] = None,
    ) -> List[Dict[str, Any]]:
        """
        Get paginated results from Microsoft Graph API.
        
        Args:
            endpoint: API endpoint
            params: Query parameters
            use_beta: Use beta API endpoint
            max_results: Maximum number of results to return
        
        Returns:
            List of all results
        """
        all_results = []
        next_link = None
        params = params or {}
        
        while True:
            if next_link:
                # Extract endpoint from nextLink
                base_url = self.beta_url if use_beta else self.base_url
                endpoint = next_link.replace(base_url, "")
                params = None
            
            response = self.get(endpoint, params=params, use_beta=use_beta)
            
            if not response:
                break
            
            # Handle different response formats
            if "value" in response:
                results = response["value"]
                all_results.extend(results)
                
                if max_results and len(all_results) >= max_results:
                    return all_results[:max_results]
                
                next_link = response.get("@odata.nextLink")
            else:
                # Single result
                all_results.append(response)
                break
            
            if not next_link:
                break
        
        return all_results
    
    def get_user_info(self, user_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        """Get user information."""
        if user_id:
            endpoint = f"/users/{user_id}"
        elif self.user_id:
            endpoint = f"/users/{self.user_id}"
        else:
            endpoint = "/me"
        
        return self.get(endpoint)
    
    def get_organization_info(self) -> Optional[Dict[str, Any]]:
        """Get organization information."""
        return self.get("/organization")

