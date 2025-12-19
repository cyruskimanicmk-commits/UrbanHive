"""
Pytest tests for Lead API endpoints.
"""
import pytest
from django.urls import reverse
from rest_framework import status
from leads.models import Lead, Company, Campaign


@pytest.mark.django_db
class TestLeadAPI:
    """Test suite for Lead API endpoints."""
    
    def test_post_create_lead(self, authenticated_client):
        """Test POST request to create a new lead."""
        url = reverse("leads_api:lead-list-create")
        data = {
            "name": "John Doe",
            "email": "john.doe@example.com",
            "phone": "+1234567890",
            "lead_source": "website",
            "consent_status": "granted",
            "status": "new",
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert "message" in response.data
        assert "lead" in response.data
        assert response.data["lead"]["name"] == "John Doe"
        assert response.data["lead"]["email"] == "john.doe@example.com"
        assert response.data["lead"]["lead_source"] == "website"
        
        # Verify lead was created in database
        lead = Lead.objects.filter(email="john.doe@example.com").first()
        assert lead is not None
        assert lead.name == "John Doe"
    
    def test_post_create_lead_with_company(self, authenticated_client, db):
        """Test POST request to create lead with company."""
        # Create a company first
        company = Company.objects.create(name="Test Company")
        
        url = reverse("leads_api:lead-list-create")
        data = {
            "name": "Jane Smith",
            "email": "jane.smith@example.com",
            "phone": "+9876543210",
            "company": company.id,
            "lead_source": "referral",
            "consent_status": "granted",
            "status": "new",
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["lead"]["company"] == company.id
        assert response.data["lead"]["company_name"] == "Test Company"
    
    def test_post_create_lead_with_campaign(self, authenticated_client, db):
        """Test POST request to create lead with campaign."""
        # Create a campaign first
        campaign = Campaign.objects.create(name="Summer Campaign 2024")
        
        url = reverse("leads_api:lead-list-create")
        data = {
            "name": "Bob Johnson",
            "email": "bob.johnson@example.com",
            "campaign": campaign.id,
            "lead_source": "email",
            "consent_status": "granted",
            "status": "new",
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_201_CREATED
        assert response.data["lead"]["campaign"] == campaign.id
        assert response.data["lead"]["campaign_name"] == "Summer Campaign 2024"
    
    def test_post_create_lead_invalid_email(self, authenticated_client):
        """Test POST request with invalid email."""
        url = reverse("leads_api:lead-list-create")
        data = {
            "name": "Invalid Email",
            "email": "invalid-email",
            "lead_source": "website",
            "consent_status": "granted",
            "status": "new",
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "error" in response.data
    
    def test_post_create_lead_missing_required_fields(self, authenticated_client):
        """Test POST request with missing required fields."""
        url = reverse("leads_api:lead-list-create")
        data = {
            "name": "Missing Fields",
            # Missing email
        }
        
        response = authenticated_client.post(url, data, format="json")
        
        assert response.status_code == status.HTTP_400_BAD_REQUEST
        assert "error" in response.data
    
    def test_get_lead_list(self, authenticated_client, db):
        """Test GET request to list all leads."""
        # Create some leads
        Lead.objects.create(
            name="Lead 1",
            email="lead1@example.com",
            lead_source="website",
            consent_status="granted",
            status="new",
        )
        Lead.objects.create(
            name="Lead 2",
            email="lead2@example.com",
            lead_source="social_media",
            consent_status="granted",
            status="contacted",
        )
        
        url = reverse("leads_api:lead-list-create")
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert isinstance(response.data, list)
        assert len(response.data) == 2
    
    def test_get_lead_list_filtered_by_status(self, authenticated_client, db):
        """Test GET request filtered by status."""
        Lead.objects.create(
            name="Lead 1",
            email="lead1@example.com",
            lead_source="website",
            status="new",
            consent_status="granted",
        )
        Lead.objects.create(
            name="Lead 2",
            email="lead2@example.com",
            lead_source="website",
            status="contacted",
            consent_status="granted",
        )
        
        url = reverse("leads_api:lead-list-create")
        response = authenticated_client.get(url, {"status": "new"})
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]["status"] == "new"
    
    def test_get_lead_list_filtered_by_source(self, authenticated_client, db):
        """Test GET request filtered by lead source."""
        Lead.objects.create(
            name="Lead 1",
            email="lead1@example.com",
            lead_source="website",
            consent_status="granted",
            status="new",
        )
        Lead.objects.create(
            name="Lead 2",
            email="lead2@example.com",
            lead_source="social_media",
            consent_status="granted",
            status="new",
        )
        
        url = reverse("leads_api:lead-list-create")
        response = authenticated_client.get(url, {"lead_source": "website"})
        
        assert response.status_code == status.HTTP_200_OK
        assert len(response.data) == 1
        assert response.data[0]["lead_source"] == "website"
    
    def test_get_lead_detail(self, authenticated_client, db):
        """Test GET request for specific lead."""
        lead = Lead.objects.create(
            name="Test Lead",
            email="test@example.com",
            lead_source="website",
            consent_status="granted",
            status="new",
        )
        
        url = reverse("leads_api:lead-detail", kwargs={"pk": lead.id})
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data["id"] == lead.id
        assert response.data["name"] == "Test Lead"
        assert response.data["email"] == "test@example.com"
    
    def test_get_lead_detail_not_found(self, authenticated_client):
        """Test GET request for non-existent lead."""
        url = reverse("leads_api:lead-detail", kwargs={"pk": 99999})
        response = authenticated_client.get(url)
        
        assert response.status_code == status.HTTP_404_NOT_FOUND
        assert "error" in response.data
    
    def test_put_update_lead(self, authenticated_client, db):
        """Test PUT request to update lead."""
        lead = Lead.objects.create(
            name="Original Name",
            email="original@example.com",
            lead_source="website",
            consent_status="granted",
            status="new",
        )
        
        url = reverse("leads_api:lead-detail", kwargs={"pk": lead.id})
        data = {
            "name": "Updated Name",
            "email": "updated@example.com",
            "lead_source": "referral",
            "consent_status": "granted",
            "status": "contacted",
        }
        
        response = authenticated_client.put(url, data, format="json")
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data["lead"]["name"] == "Updated Name"
        assert response.data["lead"]["email"] == "updated@example.com"
        assert response.data["lead"]["status"] == "contacted"
        
        # Verify update in database
        lead.refresh_from_db()
        assert lead.name == "Updated Name"
        assert lead.status == "contacted"
    
    def test_patch_update_lead(self, authenticated_client, db):
        """Test PATCH request to partially update lead."""
        lead = Lead.objects.create(
            name="Original Name",
            email="original@example.com",
            lead_source="website",
            consent_status="granted",
            status="new",
        )
        
        url = reverse("leads_api:lead-detail", kwargs={"pk": lead.id})
        data = {
            "status": "qualified",
        }
        
        response = authenticated_client.patch(url, data, format="json")
        
        assert response.status_code == status.HTTP_200_OK
        assert response.data["lead"]["status"] == "qualified"
        assert response.data["lead"]["name"] == "Original Name"  # Unchanged
        
        # Verify partial update in database
        lead.refresh_from_db()
        assert lead.status == "qualified"
        assert lead.name == "Original Name"
    
    def test_delete_lead(self, authenticated_client, db):
        """Test DELETE request to soft delete lead."""
        lead = Lead.objects.create(
            name="To Delete",
            email="delete@example.com",
            lead_source="website",
            consent_status="granted",
            status="new",
        )
        
        url = reverse("leads_api:lead-detail", kwargs={"pk": lead.id})
        response = authenticated_client.delete(url)
        
        assert response.status_code == status.HTTP_200_OK
        assert "message" in response.data
        
        # Verify soft delete in database
        lead.refresh_from_db()
        assert lead.is_deleted is True
        
        # Verify lead is not in list view
        list_url = reverse("leads_api:lead-list-create")
        list_response = authenticated_client.get(list_url)
        lead_ids = [l["id"] for l in list_response.data]
        assert lead.id not in lead_ids
    
    def test_lead_requires_authentication(self, api_client):
        """Test that lead endpoints require authentication."""
        url = reverse("leads_api:lead-list-create")
        
        # GET request without authentication
        response = api_client.get(url)
        assert response.status_code == status.HTTP_401_UNAUTHORIZED
        
        # POST request without authentication
        response = api_client.post(url, {}, format="json")
        assert response.status_code == status.HTTP_401_UNAUTHORIZED

