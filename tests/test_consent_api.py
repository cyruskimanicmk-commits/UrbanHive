"""
Pytest tests for Consent API endpoints.
"""
import pytest
from django.urls import reverse
from rest_framework import status
from consent.models import Consent


@pytest.mark.django_db
class TestConsentAPI:
    """Test suite for Consent API endpoints."""
    
    def test_post_consent_accept(self, authenticated_client, test_user):
        """Test POST request to accept consent."""
        url = reverse("consent:consent_endpoint")
        data = {
            "consent_type": "marketing",
            "decision": "accept",
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert "message" in response.data
        assert "consent" in response.data
        assert response.data["consent"]["consent_type"] == "marketing"
        assert response.data["consent"]["status"] == "granted"
        assert response.data["consent"]["is_active"] is True
        
        # Verify consent was created in database
        consent = Consent.objects.filter(user=test_user, consent_type="marketing").first()
        assert consent is not None
        assert consent.status == "granted"
    
    def test_post_consent_reject(self, authenticated_client, test_user):
        """Test POST request to reject consent."""
        url = reverse("consent:consent_endpoint")
        data = {
            "consent_type": "email",
            "decision": "reject",
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["consent"]["status"] == "revoked"
        assert response.data["consent"]["is_active"] is False
    
    def test_post_consent_with_expiration(self, authenticated_client, test_user):
        """Test POST request with expiration days."""
        url = reverse("consent:consent_endpoint")
        data = {
            "consent_type": "analytics",
            "decision": "accept",
            "expires_in_days": 30,
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["consent"]["expires_at"] is not None
        
        # Verify expiration is set
        consent = Consent.objects.filter(user=test_user, consent_type="analytics").first()
        assert consent.expires_at is not None
    
    def test_post_consent_with_metadata(self, authenticated_client, test_user):
        """Test POST request with metadata."""
        url = reverse("consent:consent_endpoint")
        data = {
            "consent_type": "cookies",
            "decision": "accept",
            "metadata": {"source": "website", "page": "/privacy"},
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["consent"]["metadata"]["source"] == "website"
    
    def test_post_consent_invalid_type(self, authenticated_client):
        """Test POST request with invalid consent type."""
        url = reverse("consent:consent_endpoint")
        data = {
            "consent_type": "invalid_type",
            "decision": "accept",
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "error" in response.data
    
    def test_post_consent_missing_fields(self, authenticated_client):
        """Test POST request with missing required fields."""
        url = reverse("consent:consent_endpoint")
        data = {
            "consent_type": "marketing",
            # Missing "decision" field
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "error" in response.data
    
    def test_get_consent_list(self, authenticated_client, test_user):
        """Test GET request to list consents."""
        # Create some consent records
        Consent.objects.create(
            user=test_user,
            consent_type="marketing",
            status="granted",
        )
        Consent.objects.create(
            user=test_user,
            consent_type="email",
            status="revoked",
        )
        
        url = reverse("consent:consent_endpoint")
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert "consents" in response.data
        assert len(response.data["consents"]) == 2
    
    def test_get_consent_summary(self, authenticated_client, test_user):
        """Test GET request with summary parameter."""
        Consent.objects.create(
            user=test_user,
            consent_type="marketing",
            status="granted",
        )
        
        url = reverse("consent:consent_endpoint")
        response = authenticated_client.get(url, {"summary": "true"})
        
        assert response.status_code == status.HTTP_200_OK
        assert "summary" in response.data
        assert len(response.data["summary"]) > 0
    
    def test_get_consent_filtered_by_type(self, authenticated_client, test_user):
        """Test GET request filtered by consent type."""
        Consent.objects.create(
            user=test_user,
            consent_type="marketing",
            status="granted",
        )
        Consent.objects.create(
            user=test_user,
            consent_type="email",
            status="revoked",
        )
        
        url = reverse("consent:consent_endpoint")
        response = authenticated_client.get(url, {"consent_type": "marketing", "summary": "true"})
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data["summary"]) == 1
        assert response.data["summary"][0]["consent_type"] == "marketing"
    
    def test_get_consent_by_type(self, authenticated_client, test_user):
        """Test GET request for specific consent type."""
        Consent.objects.create(
            user=test_user,
            consent_type="marketing",
            status="granted",
        )
        
        url = reverse("consent:get_consent_by_type", kwargs={"consent_type": "marketing"})
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data["consent_type"] == "marketing"
        assert response.data["status"] == "granted"
    
    def test_get_consent_by_type_not_found(self, authenticated_client, test_user):
        """Test GET request for non-existent consent type."""
        url = reverse("consent:get_consent_by_type", kwargs={"consent_type": "marketing"})
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
    
    def test_check_active_consent(self, authenticated_client, test_user):
        """Test GET request to check active consent."""
        Consent.objects.create(
            user=test_user,
            consent_type="marketing",
            status="granted",
        )
        
        url = reverse("consent:check_active_consent", kwargs={"consent_type": "marketing"})
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data["has_active_consent"] is True
        assert response.data["is_active"] is True
    
    def test_check_active_consent_not_found(self, authenticated_client, test_user):
        """Test GET request to check active consent when not found."""
        url = reverse("consent:check_active_consent", kwargs={"consent_type": "marketing"})
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data["has_active_consent"] is False
    
    def test_consent_requires_authentication(self, api_client):
        """Test that consent endpoints require authentication."""
        url = reverse("consent:consent_endpoint")
        
        # GET request without authentication
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # POST request without authentication
        response = api_client.post(url, {}, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

