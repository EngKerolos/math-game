from django.urls import path
from django.contrib.auth import views as auth_views

from . import views


urlpatterns = [
    path("", views.home_view, name="home"),

    path("register/", views.register_view, name="register"),

    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html",
            redirect_authenticated_user=True,
        ),
        name="login"
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout"
    ),

    path("play/", views.play_view, name="play"),
    path("dashboard/", views.dashboard_view, name="dashboard"),
    path("api/question/", views.api_question, name="api_question"),
    path("api/answer/", views.api_answer, name="api_answer"),
    path("api/leaderboard/", views.api_leaderboard, name="api_leaderboard"),
]