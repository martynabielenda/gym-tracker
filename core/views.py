from django.shortcuts import render, redirect, get_object_or_404
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from core.models import Workout
from core.forms import WorkoutForm


@login_required
def dashboard(request):
    return render(request, "core/dashboard.html")

def home(request):
    return render(request, "core/home.html")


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
class CustomUserCreationForm(UserCreationForm):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        for field in self.fields.values():
            field.widget.attrs.update({
                "class": "form-control"
            })
            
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
    if request.method == "POST":
        form = WorkoutForm(request.POST)

        if form.is_valid():
            workout = form.save(commit=False)
            workout.user = request.user
            workout.save()

            return redirect("workout_list")
    else:
        form = WorkoutForm()

    return render(request, "core/add_workout.html", {
        "form": form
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