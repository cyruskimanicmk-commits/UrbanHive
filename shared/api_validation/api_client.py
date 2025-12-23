"""
API client for making requests and validating responses.
"""
import logging
import requests
from typing import Dict, Any, Optional, Tuple
from django.conf import settings
from django.contrib.auth import get_user_model

logger = logging.getLogger(__name__)

User = get_user_model()


class APIClient:
    """
    Client for making API requests and validating responses.
    """
    
    def __init__(self, base_url: str = None, auth_token: str = None):
        """
        Initialize API client.
        
        Args:
            base_url: Base URL for API (defaults to localhost:8000)
            auth_token: JWT authentication token (optional)
        """
        self.base_url = base_url or "http://localhost:8000"
        self.auth_token = auth_token
        self.session = requests.Session()
        
        # Set default headers
        self.session.headers.update({
            "Content-Type": "application/json",
            "Accept": "application/json",
        })
        
        if self.auth_token:
            self.session.headers.update({
                "Authorization": f"Bearer {self.auth_token}",
            })
    
    def get_token_for_user(self, email: str = None, password: str = None):
        """
        Get JWT token for a user.
        
        Args:
            email: User email (defaults to first staff user)
            password: User password (optional, creates token without auth)
        """
        if email and password:
            # Login to get token
            login_url = f"{self.base_url}/api/auth/login/"
            response = self.session.post(
                login_url,
                json={"email": email, "password": password}
            )
            
            if response.status_code == 200:
                data = response.json()
                self.auth_token = data.get("access")
                self.session.headers.update({
                    "Authorization": f"Bearer {self.auth_token}",
                })
                logger.info(f"Authenticated as {email}")
                return self.auth_token
        else:
            # Get token for first staff user (for testing)
            try:
                user = User.objects.filter(is_staff=True).first()
                if user:
                    # Generate token directly
                    from rest_framework_simplejwt.tokens import AccessToken
                    token = AccessToken()
                    token["user_id"] = user.id
                    self.auth_token = str(token)
                    self.session.headers.update({
                        "Authorization": f"Bearer {self.auth_token}",
                    })
                    logger.info(f"Using token for staff user: {user.email}")
                    return self.auth_token
            except Exception as e:
                logger.warning(f"Could not get token: {str(e)}")
        
        return None
    
    def make_request(
        self,
        method: str,
        endpoint: str,
        data: Dict[str, Any] = None,
        params: Dict[str, Any] = None,
        headers: Dict[str, str] = None
    ) -> Tuple[int, Any, Dict[str, str]]:
        """
        Make HTTP request to API endpoint.
        
        Args:
            method: HTTP method (GET, POST, PUT, DELETE, etc.)
            endpoint: API endpoint path (e.g., "/api/leads/")
            data: Request body data (for POST, PUT, PATCH)
            params: Query parameters
            headers: Additional headers
            
        Returns:
            Tuple of (status_code, response_data, response_headers)
        """
        url = f"{self.base_url}{endpoint}"
        
        # Merge headers
        request_headers = self.session.headers.copy()
        if headers:
            request_headers.update(headers)
        
        try:
            response = self.session.request(
                method=method.upper(),
                url=url,
                json=data,
                params=params,
                headers=request_headers,
                timeout=30
            )
            
            # Parse response
            try:
                response_data = response.json()
            except ValueError:
                response_data = response.text
            
            return response.status_code, response_data, dict(response.headers)
        
        except requests.exceptions.RequestException as e:
            logger.error(f"Request failed: {str(e)}")
            return 0, {"error": str(e)}, {}
    
    def test_endpoint(
        self,
        endpoint: str,
        method: str = "GET",
        request_body: Dict[str, Any] = None,
        params: Dict[str, Any] = None,
        headers: Dict[str, str] = None
    ) -> Dict[str, Any]:
        """
        Test an API endpoint and return full response info.
        
        Args:
            endpoint: API endpoint path
            method: HTTP method
            request_body: Request body
            params: Query parameters
            headers: Additional headers
            
        Returns:
            Dictionary with request and response info
        """
        status_code, response_data, response_headers = self.make_request(
            method=method,
            endpoint=endpoint,
            data=request_body,
            params=params,
            headers=headers
        )
        
        return {
            "endpoint": endpoint,
            "method": method,
            "request_body": request_body,
            "request_params": params,
            "request_headers": headers,
            "status_code": status_code,
            "response_data": response_data,
            "response_headers": response_headers,
        }

