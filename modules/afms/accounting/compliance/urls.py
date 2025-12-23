"""
URL configuration for compliance app
"""

from django.urls import path
from . import views

app_name = 'compliance'

urlpatterns = [
    path('', views.compliance_dashboard, name='dashboard'),
    path('calendar/', views.compliance_calendar_view, name='calendar'),
    path('governance/', views.governance_overview, name='governance'),
    path('licensing/', views.licensing_overview, name='licensing'),
    path('land-acquisition/', views.land_acquisition_pipeline, name='land_acquisition'),
    path('tax/', views.tax_compliance_overview, name='tax'),
    path('payroll/', views.payroll_compliance_overview, name='payroll'),
    path('register/', views.compliance_register_view, name='register'),
    path('audit-folders/', views.audit_folders_view, name='audit_folders'),
]





