"""
Django app configuration for shared RBAC.
"""
from django.apps import AppConfig


class SharedRbacConfig(AppConfig):
    default_auto_field = 'django.db.models.BigAutoField'
    name = 'shared_rbac'
    verbose_name = 'Shared RBAC'







