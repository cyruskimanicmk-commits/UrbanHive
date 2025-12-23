"""
Social publishing API URLs.
"""
from django.urls import path
from .views import SocialDraftView, SocialDraftDetailView, SocialDraftApproveView, SocialDraftPublishView

urlpatterns = [
    path("drafts/", SocialDraftView.as_view(), name="social-draft-list"),
    path("drafts/<uuid:draft_id>/", SocialDraftDetailView.as_view(), name="social-draft-detail"),
    path("drafts/<uuid:draft_id>/approve/", SocialDraftApproveView.as_view(), name="social-draft-approve"),
    path("drafts/<uuid:draft_id>/publish/", SocialDraftPublishView.as_view(), name="social-draft-publish"),
]





