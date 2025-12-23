"""
URL configuration for Microsoft 365 API endpoints.
"""
from django.urls import path
from . import auth_views, views

app_name = 'microsoft_365'

urlpatterns = [
    # OAuth Authentication
    path('oauth/initiate/', auth_views.initiate_oauth, name='oauth_initiate'),
    path('oauth/callback/', auth_views.oauth_callback, name='oauth_callback'),
    path('oauth/check/', auth_views.check_connection, name='oauth_check'),
    path('oauth/disconnect/', auth_views.disconnect, name='oauth_disconnect'),
    
    # Core Productivity Apps
    path('word/documents/', views.word_documents, name='word_documents'),
    path('excel/workbooks/', views.excel_workbooks, name='excel_workbooks'),
    path('outlook/send-email/', views.send_email, name='send_email'),
    path('outlook/messages/', views.get_messages, name='get_messages'),
    
    # Collaboration
    path('teams/', views.get_teams, name='get_teams'),
    path('teams/<str:team_id>/channels/', views.get_channels, name='get_channels'),
    path('teams/<str:team_id>/channels/<str:channel_id>/messages/', views.send_teams_message, name='send_teams_message'),
    path('onedrive/items/', views.get_drive_items, name='get_drive_items'),
    path('sharepoint/sites/', views.get_sites, name='get_sites'),
    path('sharepoint/sites/<str:site_id>/lists/', views.get_lists, name='get_lists'),
    
    # Power Platform
    path('power-apps/', views.get_power_apps, name='get_power_apps'),
    path('power-automate/flows/', views.get_power_automate_flows, name='get_power_automate_flows'),
    path('power-bi/reports/', views.get_power_bi_reports, name='get_power_bi_reports'),
    
    # Security
    path('security/alerts/', views.get_security_alerts, name='get_security_alerts'),
    path('entra-id/users/', views.get_users, name='get_users'),
    path('intune/devices/', views.get_devices, name='get_devices'),
]





