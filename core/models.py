from django.db import models
from django.contrib.auth.models import User
from django.db.models.functions import Lower


class Category(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.TextField(blank=True)

    class Meta:
        verbose_name_plural = "Categories"

    def __str__(self):
        return self.name


class Exercise(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="custom_exercises"
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.PROTECT,
        related_name="exercises"
    )
    name = models.CharField(max_length=100)
    description = models.TextField(blank=True)

    class Meta:
        ordering = ["name"]

    def __str__(self):
        return self.name


class Workout(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="workouts"
    )
    name = models.CharField(max_length=150)
    workout_date = models.DateField()
    duration = models.PositiveIntegerField(
        help_text="Duration in minutes"
    )
    notes = models.TextField(blank=True)

    def __str__(self):
        return self.name


class WorkoutExercise(models.Model):
    workout = models.ForeignKey(
        Workout,
        on_delete=models.CASCADE,
        related_name="workout_exercises"
    )
    exercise = models.ForeignKey(
        Exercise,
        on_delete=models.PROTECT,
        related_name="workout_exercises"
    )
    exercise_order = models.PositiveIntegerField()
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["exercise_order"]

    def __str__(self):
        return f"{self.workout.name} - {self.exercise.name}"


class ExerciseSet(models.Model):
    workout_exercise = models.ForeignKey(
        WorkoutExercise,
        on_delete=models.CASCADE,
        related_name="sets"
    )
    set_number = models.PositiveIntegerField()
    repetitions = models.PositiveIntegerField()
    weight = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True
    )
    no_additional_weight = models.BooleanField(default=False)

    class Meta:
        ordering = ["set_number"]

    def __str__(self):
        return f"Set {self.set_number}"
    

class WorkoutPlan(models.Model):
    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="workout_plans"
    )

    name = models.CharField(max_length=150)

    description = models.TextField(blank=True)

    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["name"]

        constraints = [
            models.UniqueConstraint(
                Lower("name"),
                "user",
                name="unique_workout_plan_name_per_user"
            )
        ]

    def __str__(self):
        return self.name


class WorkoutPlanExercise(models.Model):
    plan = models.ForeignKey(
        WorkoutPlan,
        on_delete=models.CASCADE,
        related_name="plan_exercises"
    )
    exercise = models.ForeignKey(
        Exercise,
        on_delete=models.PROTECT,
        related_name="plan_exercises"
    )
    exercise_order = models.PositiveIntegerField()
    sets = models.PositiveIntegerField(default=3)
    repetitions = models.PositiveIntegerField(default=10)
    suggested_weight = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True
    )
    notes = models.TextField(blank=True)

    class Meta:
        ordering = ["exercise_order"]

    def __str__(self):
        return f"{self.plan.name} - {self.exercise.name}"

class WorkoutPlanSet(models.Model):
    workout_plan_exercise = models.ForeignKey(
        WorkoutPlanExercise,
        on_delete=models.CASCADE,
        related_name="plan_sets"
    )
    set_number = models.PositiveIntegerField()
    repetitions = models.PositiveIntegerField(default=10)
    suggested_weight = models.DecimalField(
        max_digits=6,
        decimal_places=2,
        null=True,
        blank=True
    )

    class Meta:
        ordering = ["set_number"]
        unique_together = ("workout_plan_exercise", "set_number")

    def __str__(self):
        return (
            f"Seria {self.set_number} - "
            f"{self.workout_plan_exercise.exercise.name}"
        )


class PlannedWorkout(models.Model):
    STATUS_CHOICES = [
        ("planned", "Zaplanowany"),
        ("completed", "Wykonany"),
        ("skipped", "Pominięty"),
    ]

    user = models.ForeignKey(
        User,
        on_delete=models.CASCADE,
        related_name="planned_workouts"
    )

    workout_plan = models.ForeignKey(
        WorkoutPlan,
        on_delete=models.CASCADE,
        related_name="scheduled_workouts"
    )

    date = models.DateField()

    time = models.TimeField(
        null=True,
        blank=True
    )

    location = models.CharField(
        max_length=200,
        blank=True
    )

    notes = models.TextField(
        blank=True
    )

    status = models.CharField(
        max_length=20,
        choices=STATUS_CHOICES,
        default="planned"
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["date", "time"]

    def __str__(self):
        return f"{self.workout_plan.name} - {self.date}"
