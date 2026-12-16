
import re
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import models, transaction

from core.models import Workout, Exercise, WorkoutExercise, ExerciseSet
from core.forms import WorkoutForm, ExerciseForm


@login_required
def dashboard(request):
    return render(request, "core/dashboard.html")


def home(request):
    return render(request, "core/home.html")


class CustomUserCreationForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "form-control"
            })


def register(request):
    if request.method == "POST":
        form = CustomUserCreationForm(request.POST)

        if form.is_valid():
            user = form.save()
            login(request, user)
            return redirect("home")
    else:
        form = CustomUserCreationForm()

    return render(request, "core/register.html", {"form": form})


@login_required
def workout_list(request):
    workouts = Workout.objects.filter(
        user=request.user
    ).order_by("-workout_date")

    return render(request, "core/workout_list.html", {
        "workouts": workouts
    })


@login_required
def add_workout(request):
    available_exercises = Exercise.objects.filter(
        models.Q(user__isnull=True) |
        models.Q(user=request.user)
    ).select_related("category").order_by("category__name", "name")

    if request.method == "POST":
        form = WorkoutForm(request.POST)

        if form.is_valid():
            errors = []
            exercises_data = []

            exercise_ids = []

            for key in request.POST.keys():
                match = re.fullmatch(r"exercise_(\d+)", key)

                if match:
                    exercise_ids.append(int(match.group(1)))

            if not exercise_ids:
                errors.append("Dodaj przynajmniej jedno ćwiczenie.")

            for exercise_order, exercise_id in enumerate(sorted(exercise_ids), start=1):
                selected_exercise_id = request.POST.get(
                    f"exercise_{exercise_id}"
                )

                exercise = available_exercises.filter(
                    id=selected_exercise_id
                ).first()

                if exercise is None:
                    errors.append(
                        "Jedno z wybranych ćwiczeń jest nieprawidłowe."
                    )
                    continue

                notes = request.POST.get(
                    f"exercise_notes_{exercise_id}", ""
                )

                set_ids = []

                for key in request.POST.keys():
                    match = re.fullmatch(
                        rf"repetitions_{exercise_id}_(\d+)",
                        key
                    )

                    if match:
                        set_ids.append(int(match.group(1)))

                if not set_ids:
                    errors.append(
                        f"Dodaj przynajmniej jedną serię dla ćwiczenia: {exercise.name}."
                    )
                    continue

                sets_data = []

                for set_number, set_id in enumerate(sorted(set_ids), start=1):
                    repetitions_value = request.POST.get(
                        f"repetitions_{exercise_id}_{set_id}", ""
                    )

                    weight_value = request.POST.get(
                        f"weight_{exercise_id}_{set_id}", ""
                    )

                    no_additional_weight = (
                        request.POST.get(
                            f"no_additional_weight_{exercise_id}_{set_id}"
                        ) == "on"
                    )

                    try:
                        repetitions = int(repetitions_value)

                        if repetitions < 1:
                            raise ValueError

                    except (ValueError, TypeError):
                        errors.append(
                            f"Podaj prawidłową liczbę powtórzeń w ćwiczeniu: {exercise.name}."
                        )
                        continue

                    if no_additional_weight:
                        weight = None
                    else:
                        try:
                            weight = Decimal(weight_value)

                            if not weight.is_finite() or weight < 0:
                                raise InvalidOperation

                            if weight > Decimal("9999.99"):
                                raise InvalidOperation

                        except (InvalidOperation, ValueError, TypeError):
                            errors.append(
                                f"Podaj prawidłowy ciężar lub zaznacz brak dodatkowego ciężaru w ćwiczeniu: {exercise.name}."
                            )
                            continue

                    sets_data.append({
                        "set_number": set_number,
                        "repetitions": repetitions,
                        "weight": weight,
                        "no_additional_weight": no_additional_weight,
                    })

                exercises_data.append({
                    "exercise": exercise,
                    "exercise_order": exercise_order,
                    "notes": notes,
                    "sets": sets_data,
                })

            if errors:
                for error in errors:
                    form.add_error(None, error)
            else:
                with transaction.atomic():
                    workout = form.save(commit=False)
                    workout.user = request.user
                    workout.save()

                    for exercise_data in exercises_data:
                        workout_exercise = WorkoutExercise.objects.create(
                            workout=workout,
                            exercise=exercise_data["exercise"],
                            exercise_order=exercise_data["exercise_order"],
                            notes=exercise_data["notes"],
                        )

                        for set_data in exercise_data["sets"]:
                            ExerciseSet.objects.create(
                                workout_exercise=workout_exercise,
                                set_number=set_data["set_number"],
                                repetitions=set_data["repetitions"],
                                weight=set_data["weight"],
                                no_additional_weight=set_data["no_additional_weight"],
                            )

                return redirect("workout_list")

    else:
        form = WorkoutForm()

    return render(request, "core/add_workout.html", {
        "form": form,
        "available_exercises": available_exercises
    })


@login_required
def workout_detail(request, workout_id):
    workout = get_object_or_404(
        Workout.objects.prefetch_related(
            "workout_exercises__exercise__category",
            "workout_exercises__sets"
        ),
        id=workout_id,
        user=request.user
    )

    return render(request, "core/workout_detail.html", {
        "workout": workout
    })


@login_required
def edit_workout(request, workout_id):
    workout = get_object_or_404(
        Workout,
        id=workout_id,
        user=request.user
    )

    if request.method == "POST":
        form = WorkoutForm(request.POST, instance=workout)

        if form.is_valid():
            form.save()
            return redirect("workout_list")
    else:
        form = WorkoutForm(instance=workout)

    return render(request, "core/edit_workout.html", {
        "form": form,
        "workout": workout
    })


@login_required
def delete_workout(request, workout_id):
    workout = get_object_or_404(
        Workout,
        id=workout_id,
        user=request.user
    )

    if request.method == "POST":
        workout.delete()
        return redirect("workout_list")

    return redirect("workout_list")


@login_required
def exercise_list(request):
    exercises = Exercise.objects.filter(
        models.Q(user__isnull=True) |
        models.Q(user=request.user)
    ).select_related("category").order_by("name")

    return render(request, "core/exercise_list.html", {
        "exercises": exercises
    })


@login_required
def add_exercise(request):
    if request.method == "POST":
        form = ExerciseForm(request.POST)

        if form.is_valid():
            exercise = form.save(commit=False)
            exercise.user = request.user
            exercise.save()
            return redirect("exercise_list")
    else:
        form = ExerciseForm()

    return render(request, "core/add_exercise.html", {
        "form": form
    })


@login_required
def edit_exercise(request, exercise_id):
    exercise = get_object_or_404(
        Exercise,
        id=exercise_id,
        user=request.user
    )

    if request.method == "POST":
        form = ExerciseForm(request.POST, instance=exercise)

        if form.is_valid():
            form.save()
            return redirect("exercise_list")
    else:
        form = ExerciseForm(instance=exercise)

    return render(request, "core/edit_exercise.html", {
        "form": form,
        "exercise": exercise
    })


@login_required
def delete_exercise(request, exercise_id):
    exercise = get_object_or_404(
        Exercise,
        id=exercise_id,
        user=request.user
    )

    if request.method == "POST":
        exercise.delete()

    return redirect("exercise_list")
