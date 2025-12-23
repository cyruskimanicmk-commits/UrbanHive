from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("refresh/", views.refresh_token_view, name="refresh"),
    path("register/", views.register_view, name="register"),
    path("profile/", views.user_profile_view, name="profile"),
    path("step-up/verify/", views.step_up_verify_view, name="step_up_verify"),
    path("device/posture/", views.device_posture_view, name="device_posture"),
    path("force-logout/", views.force_logout_view, name="force_logout"),
    path("offboard/", views.offboard_user_view, name="offboard_user"),
    path("mfa/enroll/start/", views.totp_enroll_start_view, name="mfa_enroll_start"),
    path("mfa/enroll/confirm/", views.totp_enroll_confirm_view, name="mfa_enroll_confirm"),
    path("mfa/disable/", views.totp_disable_view, name="mfa_disable"),
]

