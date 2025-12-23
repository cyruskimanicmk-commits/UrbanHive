"""
Django app configuration for shared audit.
"""
from django.apps import AppConfig


class SharedAuditConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'shared_audit'
    verbose_name = 'Shared Audit'







