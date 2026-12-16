from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from core import views

urlpatterns = [
    path("admin/", admin.site.urls),

    path("", views.home, name="home"),

    path("dashboard/", views.dashboard, name="dashboard"),
    
    path("workouts/", views.workout_list, name="workout_list"),
    
    path("workouts/add/", views.add_workout, name="add_workout"),
    
    path(
    "workouts/<int:workout_id>/edit/", views.edit_workout, name="edit_workout"),
    
    path(
    "workouts/<int:workout_id>/delete/", views.delete_workout, name="delete_workout"),

    path("register/", views.register, name="register"),

    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="registration/login.html"
        ),
        name="login"
    ),

    path(
        "logout/",
        auth_views.LogoutView.as_view(),
        name="logout"
    ),
]
