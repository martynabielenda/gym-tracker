from django.contrib import admin
from django.urls import path
from django.contrib.auth import views as auth_views
from core import views


urlpatterns = [
    path("admin/", admin.site.urls),

    path("", views.home, name="home"),
    path("dashboard/", views.dashboard, name="dashboard"),

    # Treningi
    path("workouts/", views.workout_list, name="workout_list"),
    path("workouts/add/", views.add_workout, name="add_workout"),

    path(
        "workouts/<int:workout_id>/",
        views.workout_detail,
        name="workout_detail"
    ),
    path(
        "workouts/<int:workout_id>/edit/",
        views.edit_workout,
        name="edit_workout"
    ),
    path(
        "workouts/<int:workout_id>/delete/",
        views.delete_workout,
        name="delete_workout"
    ),

    # Ćwiczenia w treningach
    path(
        "workouts/<int:workout_id>/exercises/<int:workout_exercise_id>/edit/",
        views.edit_workout_exercise,
        name="edit_workout_exercise"
    ),
    path(
        "workouts/<int:workout_id>/exercises/<int:workout_exercise_id>/delete/",
        views.delete_workout_exercise,
        name="delete_workout_exercise"
    ),
    path(
        "workouts/<int:workout_id>/exercises/<int:workout_exercise_id>/sets/add/",
        views.add_exercise_set,
        name="add_exercise_set"
    ),
    path(
        "workouts/<int:workout_id>/exercises/<int:workout_exercise_id>/sets/<int:set_id>/edit/",
        views.edit_exercise_set,
        name="edit_exercise_set"
    ),
    path(
        "workouts/<int:workout_id>/exercises/<int:workout_exercise_id>/sets/<int:set_id>/delete/",
        views.delete_exercise_set,
        name="delete_exercise_set"
    ),

    # Plany treningowe
    path(
        "plans/",
        views.workout_plan_list,
        name="workout_plan_list"
    ),
    path(
        "plans/add/",
        views.add_workout_plan,
        name="add_workout_plan"
    ),
    path(
        "plans/<int:plan_id>/",
        views.workout_plan_detail,
        name="workout_plan_detail"
    ),
    path(
        "plans/<int:plan_id>/edit/",
        views.edit_workout_plan,
        name="edit_workout_plan"
    ),
    path(
        "plans/<int:plan_id>/delete/",
        views.delete_workout_plan,
        name="delete_workout_plan"
    ),
    path(
        "plans/<int:plan_id>/exercises/add/",
        views.add_workout_plan_exercise,
        name="add_workout_plan_exercise"
    ),
    path(
        "plans/<int:plan_id>/exercises/<int:plan_exercise_id>/edit/",
        views.edit_workout_plan_exercise,
        name="edit_workout_plan_exercise"
    ),
    path(
        "plans/<int:plan_id>/exercises/<int:plan_exercise_id>/delete/",
        views.delete_workout_plan_exercise,
        name="delete_workout_plan_exercise"
    ),

    # Kalendarz treningów
    path(
        "calendar/",
        views.workout_calendar,
        name="workout_calendar"
    ),
    path(
        "calendar/add/",
        views.add_planned_workout,
        name="add_planned_workout"
    ),
    path(
        "calendar/<int:planned_workout_id>/edit/",
        views.edit_planned_workout,
        name="edit_planned_workout"
    ),
    path(
        "calendar/<int:planned_workout_id>/delete/",
        views.delete_planned_workout,
        name="delete_planned_workout"
    ),

    # Biblioteka ćwiczeń
    path("exercises/", views.exercise_list, name="exercise_list"),
    path("exercises/add/", views.add_exercise, name="add_exercise"),
    path(
        "exercises/categories/add/",
        views.add_category,
        name="add_category"
    ),
    path(
        "exercises/<int:exercise_id>/edit/",
        views.edit_exercise,
        name="edit_exercise"
    ),
    path(
        "exercises/<int:exercise_id>/delete/",
        views.delete_exercise,
        name="delete_exercise"
    ),

    # Konto użytkownika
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
