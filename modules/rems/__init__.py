"""
REMS module initialization.
This ensures Celery is loaded when Django starts.
"""

# This will make sure the app is always imported when
# Django starts so that shared_task will use this app.
# Temporarily disabled to run migrations
try:
    from .celery_app import app as celery_app
    __all__ = ("celery_app",)
except ImportError:
    # Celery not available during migrations
    __all__ = ()


