from django.urls import path

from . import views

urlpatterns = [
    path("projects/<uuid:project_id>/closure-pack/start/", views.ClosurePackStartView.as_view(), name="closure-pack-start"),
    path("closure-packs/<uuid:pack_id>/", views.ClosurePackDetailView.as_view(), name="closure-pack-detail"),
    path("closure-tasks/<uuid:task_id>/complete/", views.ClosureTaskUpdateView.as_view(), name="closure-task-complete"),
    path("closure-approvals/<uuid:approval_id>/decision/", views.ClosureApprovalDecisionView.as_view(), name="closure-approval-decision"),
]
