from django.urls import path
from . import views

app_name = "accounts"

urlpatterns = [
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("refresh/", views.refresh_token_view, name="refresh"),
    path("register/", views.register_view, name="register"),
    path("profile/", views.user_profile_view, name="profile"),
]

