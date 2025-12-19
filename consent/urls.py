from django.urls import path
from . import views
from . import export_views

app_name = "consent"

urlpatterns = [
    # Main consent endpoint (GET for status, POST for recording)
    path("", views.consent_endpoint, name="consent_endpoint"),
    
    # Get consent by type (GET)
    path("<str:consent_type>/", views.get_consent_by_type, name="get_consent_by_type"),
    
    # Check active consent (GET)
    path("<str:consent_type>/active/", views.check_active_consent, name="check_active_consent"),
    
    # Export endpoints (staff/admin only)
    path("export/", export_views.export_consents_csv, name="export_consents_csv"),
    path("export/summary/", export_views.export_consents_summary_csv, name="export_consents_summary_csv"),
    # Privacy requests
    path("privacy/access", views.request_data_access, name="privacy_access"),
    path("privacy/erase", views.request_data_erasure, name="privacy_erase"),
]

