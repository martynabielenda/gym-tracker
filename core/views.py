
import re
import calendar
from collections import Counter, defaultdict
from datetime import date, timedelta
from decimal import Decimal, InvalidOperation

from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.db import models, transaction
from django.utils import timezone

from core.models import Workout, Exercise, WorkoutExercise, ExerciseSet, WorkoutPlan, WorkoutPlanExercise, WorkoutPlanSet, PlannedWorkout
from core.forms import WorkoutForm, ExerciseForm, WorkoutExerciseForm, ExerciseSetForm, WorkoutPlanForm, WorkoutPlanExerciseForm, WorkoutPlanSetFormSet, PlannedWorkoutForm


def subtract_months(original_date, months):
    month_index = original_date.year * 12 + original_date.month - 1 - months
    year, month_index = divmod(month_index, 12)
    month = month_index + 1
    day = min(original_date.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


@login_required
def dashboard(request):
    today = timezone.localdate()
    period = request.GET.get("period", "6months")

    allowed_periods = ["week", "month", "6months", "year", "all", "custom"]
    if period not in allowed_periods:
        period = "6months"

    user_workouts = Workout.objects.filter(user=request.user)
    custom_error = ""

    if period == "week":
        start_date = today - timedelta(days=6)
        end_date = today
    elif period == "month":
        start_date = subtract_months(today, 1)
        end_date = today
    elif period == "6months":
        start_date = subtract_months(today, 6)
        end_date = today
    elif period == "year":
        start_date = subtract_months(today, 12)
        end_date = today
    elif period == "all":
        first_workout = user_workouts.order_by("workout_date").first()
        start_date = first_workout.workout_date if first_workout else today
        end_date = today
    else:
        try:
            start_date = date.fromisoformat(request.GET.get("start_date", ""))
            end_date = date.fromisoformat(request.GET.get("end_date", ""))
            if start_date > end_date:
                raise ValueError
        except (ValueError, TypeError):
            period = "custom"
            start_date = subtract_months(today, 1)
            end_date = today
            custom_error = "Wybierz prawidłowy zakres dat."

    workouts = user_workouts.filter(
        workout_date__range=(start_date, end_date)
    )

    total_workouts = workouts.count()
    total_duration = workouts.aggregate(
        total=models.Sum("duration")
    )["total"] or 0

    total_duration_hours = total_duration // 60
    total_duration_minutes = total_duration % 60

    last_workout = workouts.order_by("-workout_date", "-id").first()

    total_sets = ExerciseSet.objects.filter(
        workout_exercise__workout__user=request.user,
        workout_exercise__workout__workout_date__range=(start_date, end_date)
    ).count()

    workout_counts = Counter(workouts.values_list("workout_date", flat=True))
    labels = []
    chart_values = []

    number_of_days = (end_date - start_date).days

    if number_of_days <= 31:
        current_date = start_date
        while current_date <= end_date:
            labels.append(current_date.strftime("%d.%m"))
            chart_values.append(workout_counts.get(current_date, 0))
            current_date += timedelta(days=1)

        chart_title = "Liczba treningów w poszczególnych dniach"
    else:
        current_month = date(start_date.year, start_date.month, 1)
        last_month = date(end_date.year, end_date.month, 1)

        while current_month <= last_month:
            labels.append(current_month.strftime("%m.%Y"))
            monthly_count = sum(
                count
                for workout_date, count in workout_counts.items()
                if (
                    workout_date.year == current_month.year
                    and workout_date.month == current_month.month
                )
            )
            chart_values.append(monthly_count)

            next_month_year = current_month.year + (
                1 if current_month.month == 12 else 0
            )
            next_month_number = (
                1 if current_month.month == 12
                else current_month.month + 1
            )
            current_month = date(next_month_year, next_month_number, 1)

        chart_title = "Liczba treningów w poszczególnych miesiącach"

    # Statystyki progresu wybranego ćwiczenia — cała historia użytkownika.
    available_exercises = Exercise.objects.filter(
        models.Q(user__isnull=True) | models.Q(user=request.user),
        workout_exercises__workout__user=request.user
    ).distinct().order_by("name")

    selected_exercise = None
    exercise_chart_labels = []
    exercise_chart_values = []
    personal_record = None
    highest_repetitions = None
    total_training_volume = Decimal("0")
    exercise_sessions_count = 0

    exercise_id = request.GET.get("exercise_id")

    if exercise_id:
        selected_exercise = available_exercises.filter(id=exercise_id).first()

    if selected_exercise is None:
        selected_exercise = available_exercises.first()

    if selected_exercise:
        exercise_sets = ExerciseSet.objects.filter(
            workout_exercise__workout__user=request.user,
            workout_exercise__exercise=selected_exercise
        ).select_related(
            "workout_exercise__workout"
        ).order_by(
            "workout_exercise__workout__workout_date",
            "workout_exercise__workout_id",
            "set_number"
        )

        # Najlepszy ciężar w każdej sesji treningowej.
        session_max_weights = defaultdict(lambda: None)
        session_dates = {}

        for exercise_set in exercise_sets:
            workout = exercise_set.workout_exercise.workout
            workout_id = workout.id
            session_dates[workout_id] = workout.workout_date

            if (
                highest_repetitions is None
                or exercise_set.repetitions > highest_repetitions
            ):
                highest_repetitions = exercise_set.repetitions

            if exercise_set.weight is not None:
                weight = exercise_set.weight

                if personal_record is None or weight > personal_record:
                    personal_record = weight

                total_training_volume += weight * exercise_set.repetitions

                current_max = session_max_weights[workout_id]
                if current_max is None or weight > current_max:
                    session_max_weights[workout_id] = weight

        exercise_sessions_count = len(session_dates)

        for workout_id, workout_date in sorted(
            session_dates.items(),
            key=lambda item: (item[1], item[0])
        ):
            max_weight = session_max_weights[workout_id]

            # Serie bez dodatkowego obciążenia nie są punktem 0 kg na wykresie.
            if max_weight is not None:
                exercise_chart_labels.append(workout_date.strftime("%d.%m.%Y"))
                exercise_chart_values.append(float(max_weight))

    return render(request, "core/dashboard.html", {
        "total_workouts": total_workouts,
        "total_duration_hours": total_duration_hours,
        "total_duration_minutes": total_duration_minutes,
        "last_workout": last_workout,
        "total_sets": total_sets,
        "selected_period": period,
        "start_date": start_date.isoformat(),
        "end_date": end_date.isoformat(),
        "custom_error": custom_error,
        "chart_labels": labels,
        "chart_values": chart_values,
        "chart_title": chart_title,
        "available_exercises": available_exercises,
        "selected_exercise": selected_exercise,
        "personal_record": personal_record,
        "highest_repetitions": highest_repetitions,
        "total_training_volume": total_training_volume,
        "exercise_sessions_count": exercise_sessions_count,
        "exercise_chart_labels": exercise_chart_labels,
        "exercise_chart_values": exercise_chart_values,
    })


def home(request):
    return render(request, "core/home.html")


class CustomUserCreationForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for field in self.fields.values():
            field.widget.attrs.update({"class": "form-control"})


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
                selected_exercise_id = request.POST.get(f"exercise_{exercise_id}")

                exercise = available_exercises.filter(
                    id=selected_exercise_id
                ).first()

                if exercise is None:
                    errors.append("Jedno z wybranych ćwiczeń jest nieprawidłowe.")
                    continue

                notes = request.POST.get(f"exercise_notes_{exercise_id}", "")
                set_ids = []

                for key in request.POST.keys():
                    match = re.fullmatch(
                        rf"repetitions_{exercise_id}_(\d+)", key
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

@login_required
def edit_workout_exercise(request, workout_id, workout_exercise_id):
    workout = get_object_or_404(
        Workout,
        id=workout_id,
        user=request.user
    )

    workout_exercise = get_object_or_404(
        WorkoutExercise,
        id=workout_exercise_id,
        workout=workout
    )

    if request.method == "POST":
        form = WorkoutExerciseForm(
            request.POST,
            instance=workout_exercise,
            user=request.user
        )

        if form.is_valid():
            form.save()
            return redirect("workout_detail", workout_id=workout.id)
    else:
        form = WorkoutExerciseForm(
            instance=workout_exercise,
            user=request.user
        )

    return render(request, "core/edit_workout_exercise.html", {
        "form": form,
        "workout": workout,
        "workout_exercise": workout_exercise
    })


@login_required
def delete_workout_exercise(request, workout_id, workout_exercise_id):
    workout = get_object_or_404(
        Workout,
        id=workout_id,
        user=request.user
    )

    workout_exercise = get_object_or_404(
        WorkoutExercise,
        id=workout_exercise_id,
        workout=workout
    )

    if request.method == "POST":
        workout_exercise.delete()

    return redirect("workout_detail", workout_id=workout.id)


@login_required
def add_exercise_set(request, workout_id, workout_exercise_id):
    workout = get_object_or_404(
        Workout,
        id=workout_id,
        user=request.user
    )

    workout_exercise = get_object_or_404(
        WorkoutExercise,
        id=workout_exercise_id,
        workout=workout
    )

    if request.method == "POST":
        form = ExerciseSetForm(request.POST)

        if form.is_valid():
            exercise_set = form.save(commit=False)
            exercise_set.workout_exercise = workout_exercise

            last_set = workout_exercise.sets.order_by(
                "-set_number"
            ).first()

            exercise_set.set_number = (
                last_set.set_number + 1 if last_set else 1
            )

            exercise_set.save()

    return redirect("workout_detail", workout_id=workout.id)


@login_required
def edit_exercise_set(
    request,
    workout_id,
    workout_exercise_id,
    set_id
):
    workout = get_object_or_404(
        Workout,
        id=workout_id,
        user=request.user
    )

    workout_exercise = get_object_or_404(
        WorkoutExercise,
        id=workout_exercise_id,
        workout=workout
    )

    exercise_set = get_object_or_404(
        ExerciseSet,
        id=set_id,
        workout_exercise=workout_exercise
    )

    if request.method == "POST":
        form = ExerciseSetForm(
            request.POST,
            instance=exercise_set
        )

        if form.is_valid():
            form.save()
            return redirect("workout_detail", workout_id=workout.id)
    else:
        form = ExerciseSetForm(instance=exercise_set)

    return render(request, "core/edit_exercise_set.html", {
        "form": form,
        "workout": workout,
        "workout_exercise": workout_exercise,
        "exercise_set": exercise_set
    })


@login_required
def delete_exercise_set(
    request,
    workout_id,
    workout_exercise_id,
    set_id
):
    workout = get_object_or_404(
        Workout,
        id=workout_id,
        user=request.user
    )

    workout_exercise = get_object_or_404(
        WorkoutExercise,
        id=workout_exercise_id,
        workout=workout
    )

    exercise_set = get_object_or_404(
        ExerciseSet,
        id=set_id,
        workout_exercise=workout_exercise
    )

    if request.method == "POST":
        exercise_set.delete()

        # Ponowne numerowanie serii po usunięciu.
        remaining_sets = workout_exercise.sets.order_by("set_number")

        for number, remaining_set in enumerate(remaining_sets, start=1):
            if remaining_set.set_number != number:
                remaining_set.set_number = number
                remaining_set.save(update_fields=["set_number"])

    return redirect("workout_detail", workout_id=workout.id)

@login_required
def workout_plan_list(request):
    plans = WorkoutPlan.objects.filter(
        user=request.user
    ).prefetch_related(
        "plan_exercises__exercise__category"
    )

    return render(request, "core/workout_plan_list.html", {
        "plans": plans
    })


@login_required
def workout_plan_detail(request, plan_id):
    plan = get_object_or_404(
        WorkoutPlan.objects.prefetch_related(
            "plan_exercises__exercise__category",
            "plan_exercises__plan_sets",
        ),
        id=plan_id,
        user=request.user
    )

    exercise_form = WorkoutPlanExerciseForm(user=request.user)
    set_formset = WorkoutPlanSetFormSet(prefix="sets")

    available_exercises = Exercise.objects.filter(
        models.Q(user__isnull=True) |
        models.Q(user=request.user)
    ).select_related(
        "category"
    ).order_by(
        "category__name",
        "name"
    )

    categories = (
        available_exercises
        .values("category_id", "category__name")
        .distinct()
        .order_by("category__name")
    )

    return render(request, "core/workout_plan_detail.html", {
        "plan": plan,
        "exercise_form": exercise_form,
        "set_formset": set_formset,
        "available_exercises": available_exercises,
        "categories": categories,
    })


@login_required
def add_workout_plan(request):
    if request.method == "POST":
        form = WorkoutPlanForm(
            request.POST,
            user=request.user
        )

        if form.is_valid():
            plan = form.save(commit=False)
            plan.user = request.user
            plan.save()

            return redirect("workout_plan_detail", plan_id=plan.id)
    else:
        form = WorkoutPlanForm(user=request.user)

    return render(request, "core/add_workout_plan.html", {
        "form": form
    })


@login_required
def edit_workout_plan(request, plan_id):
    plan = get_object_or_404(
        WorkoutPlan,
        id=plan_id,
        user=request.user
    )

    if request.method == "POST":
        form = WorkoutPlanForm(
            request.POST,
            instance=plan,
            user=request.user
        )

        if form.is_valid():
            form.save()
            return redirect("workout_plan_detail", plan_id=plan.id)
    else:
        form = WorkoutPlanForm(
            instance=plan,
            user=request.user
        )

    return render(request, "core/edit_workout_plan.html", {
        "form": form,
        "plan": plan
    })


@login_required
def delete_workout_plan(request, plan_id):
    plan = get_object_or_404(
        WorkoutPlan,
        id=plan_id,
        user=request.user
    )

    if request.method == "POST":
        plan.delete()

    return redirect("workout_plan_list")


@login_required
def add_workout_plan_exercise(request, plan_id):
    plan = get_object_or_404(
        WorkoutPlan,
        id=plan_id,
        user=request.user
    )

    if request.method == "POST":
        form = WorkoutPlanExerciseForm(
            request.POST,
            user=request.user
        )

        set_formset = WorkoutPlanSetFormSet(
            request.POST,
            prefix="sets"
        )

        if form.is_valid() and set_formset.is_valid():
            plan_exercise = form.save(commit=False)
            plan_exercise.plan = plan

            last_exercise = plan.plan_exercises.order_by(
                "-exercise_order"
            ).first()

            plan_exercise.exercise_order = (
                last_exercise.exercise_order + 1
                if last_exercise else 1
            )

            plan_exercise.save()

            for number, set_form in enumerate(
                set_formset.forms,
                start=1
            ):
                if set_form.cleaned_data.get("DELETE"):
                    continue

                plan_set = set_form.save(commit=False)
                plan_set.workout_plan_exercise = plan_exercise
                plan_set.set_number = number
                plan_set.save()

            return redirect(
                "workout_plan_detail",
                plan_id=plan.id
            )

        available_exercises = Exercise.objects.filter(
            models.Q(user__isnull=True) |
            models.Q(user=request.user)
        ).select_related(
            "category"
        ).order_by(
            "category__name",
            "name"
        )

        categories = (
            available_exercises
            .values("category_id", "category__name")
            .distinct()
            .order_by("category__name")
        )

        return render(request, "core/workout_plan_detail.html", {
            "plan": plan,
            "exercise_form": form,
            "set_formset": set_formset,
            "available_exercises": available_exercises,
            "categories": categories,
        })

    return redirect(
        "workout_plan_detail",
        plan_id=plan.id
    )


@login_required
def edit_workout_plan_exercise(request, plan_id, plan_exercise_id):
    plan = get_object_or_404(
        WorkoutPlan,
        id=plan_id,
        user=request.user
    )

    plan_exercise = get_object_or_404(
        WorkoutPlanExercise,
        id=plan_exercise_id,
        plan=plan
    )

    if request.method == "POST":
        form = WorkoutPlanExerciseForm(
            request.POST,
            instance=plan_exercise,
            user=request.user
        )

        set_formset = WorkoutPlanSetFormSet(
            request.POST,
            instance=plan_exercise,
            prefix="sets"
        )

        if form.is_valid() and set_formset.is_valid():
            form.save()

            number = 1

            for set_form in set_formset.forms:
                if set_form.cleaned_data.get("DELETE"):
                    if set_form.instance.pk:
                        set_form.instance.delete()
                    continue

                plan_set = set_form.save(commit=False)
                plan_set.workout_plan_exercise = plan_exercise
                plan_set.set_number = number
                plan_set.save()

                number += 1

            return redirect(
                "workout_plan_detail",
                plan_id=plan.id
            )
    else:
        form = WorkoutPlanExerciseForm(
            instance=plan_exercise,
            user=request.user
        )

        set_formset = WorkoutPlanSetFormSet(
            instance=plan_exercise,
            prefix="sets"
        )

    return render(request, "core/edit_workout_plan_exercise.html", {
        "form": form,
        "set_formset": set_formset,
        "plan": plan,
        "plan_exercise": plan_exercise
    })


@login_required
def delete_workout_plan_exercise(request, plan_id, plan_exercise_id):
    plan = get_object_or_404(
        WorkoutPlan,
        id=plan_id,
        user=request.user
    )

    plan_exercise = get_object_or_404(
        WorkoutPlanExercise,
        id=plan_exercise_id,
        plan=plan
    )

    if request.method == "POST":
        plan_exercise.delete()

        remaining_exercises = plan.plan_exercises.order_by(
            "exercise_order"
        )

        for number, item in enumerate(remaining_exercises, start=1):
            if item.exercise_order != number:
                item.exercise_order = number
                item.save(update_fields=["exercise_order"])

    return redirect("workout_plan_detail", plan_id=plan.id)


@login_required
def workout_calendar(request):
    today = timezone.localdate()

    try:
        year = int(request.GET.get("year", today.year))
        month = int(request.GET.get("month", today.month))

        if month < 1 or month > 12:
            raise ValueError
        if year < 1900 or year > 2100:
            raise ValueError

    except (TypeError, ValueError):
        year = today.year
        month = today.month

    planned_workouts = PlannedWorkout.objects.filter(
        user=request.user,
        date__year=year,
        date__month=month,
    ).select_related("workout_plan").order_by("date", "time")

    workouts_by_day = defaultdict(list)

    for workout in planned_workouts:
        workouts_by_day[workout.date.day].append(workout)

    calendar_weeks = []

    for week in calendar.monthcalendar(year, month):
        calendar_week = []

        for day in week:
            if day == 0:
                calendar_week.append({
                    "day": None,
                    "workouts": [],
                    "date": None,
                })
            else:
                calendar_week.append({
                    "day": day,
                    "workouts": workouts_by_day.get(day, []),
                    "date": date(year, month, day),
                })

        calendar_weeks.append(calendar_week)

    previous_month = month - 1
    previous_year = year

    if previous_month == 0:
        previous_month = 12
        previous_year -= 1

    next_month = month + 1
    next_year = year

    if next_month == 13:
        next_month = 1
        next_year += 1

    polish_months = [
        "",
        "Styczeń",
        "Luty",
        "Marzec",
        "Kwiecień",
        "Maj",
        "Czerwiec",
        "Lipiec",
        "Sierpień",
        "Wrzesień",
        "Październik",
        "Listopad",
        "Grudzień",
    ]

    context = {
        "calendar_weeks": calendar_weeks,
        "month_name": polish_months[month],
        "year": year,
        "today": today,
        "previous_month": previous_month,
        "previous_year": previous_year,
        "next_month": next_month,
        "next_year": next_year,
    }

    return render(request, "core/workout_calendar.html", context)


@login_required
def add_planned_workout(request):
    selected_date = timezone.localdate()

    date_value = request.GET.get("date")

    if date_value:
        try:
            selected_date = date.fromisoformat(date_value)
        except ValueError:
            pass

    if request.method == "POST":
        form = PlannedWorkoutForm(request.POST, user=request.user)

        if form.is_valid():
            planned_workout = form.save(commit=False)
            planned_workout.user = request.user
            planned_workout.save()

            return redirect(
                f"/calendar/?year={planned_workout.date.year}"
                f"&month={planned_workout.date.month}"
            )
    else:
        form = PlannedWorkoutForm(
            user=request.user,
            initial={"date": selected_date},
        )

    return render(request, "core/add_planned_workout.html", {
        "form": form,
    })


@login_required
def edit_planned_workout(request, planned_workout_id):
    planned_workout = get_object_or_404(
        PlannedWorkout,
        id=planned_workout_id,
        user=request.user,
    )

    if request.method == "POST":
        form = PlannedWorkoutForm(
            request.POST,
            instance=planned_workout,
            user=request.user,
        )

        if form.is_valid():
            planned_workout = form.save()

            return redirect(
                f"/calendar/?year={planned_workout.date.year}"
                f"&month={planned_workout.date.month}"
            )
    else:
        form = PlannedWorkoutForm(
            instance=planned_workout,
            user=request.user,
        )

    return render(request, "core/edit_planned_workout.html", {
        "form": form,
        "planned_workout": planned_workout,
    })


@login_required
def delete_planned_workout(request, planned_workout_id):
    planned_workout = get_object_or_404(
        PlannedWorkout,
        id=planned_workout_id,
        user=request.user,
    )

    if request.method == "POST":
        workout_year = planned_workout.date.year
        workout_month = planned_workout.date.month

        planned_workout.delete()

        return redirect(
            f"/calendar/?year={workout_year}&month={workout_month}"
        )

    return redirect(
        f"/calendar/?year={planned_workout.date.year}"
        f"&month={planned_workout.date.month}"
    )
