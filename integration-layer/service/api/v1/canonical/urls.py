"""Canonical registry API URLs."""
from django.urls import path
from .views import (
    CanonicalEntityView,
    DealContextValidationView,
)

urlpatterns = [
    path("entities/", CanonicalEntityView.as_view(), name="canonical-entity"),
    path(
        "validate/deal-context/",
        DealContextValidationView.as_view(),
        name="canonical-validate-deal-context",
    ),
]
